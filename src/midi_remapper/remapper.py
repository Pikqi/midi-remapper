from .config import Config


class MidiRemapper:
    def __init__(self, config: Config) -> None:
        self.current_bank = config.bank.default_bank
        self._config = config
        self._remap_set = self._build_remap_set()
        self._sysex_prefix = tuple(config.bank.sysex_prefix)

    def _build_remap_set(self) -> set[int]:
        ccs: set[int] = set()
        for r in self._config.remap.ranges:
            ccs.update(range(r.start, r.end + 1))
        return ccs

    def remap_cc(self, cc: int, value: int, channel: int) -> tuple[int, int, int] | None:
        if cc in self._remap_set:
            new_cc = cc + self.current_bank * self._config.remap.offset
            return (new_cc, value, channel)
        return None

    def handle_sysex(self, data: tuple[int, ...]) -> bool:
        prefix = self._sysex_prefix
        if len(data) > len(prefix) and data[: len(prefix)] == prefix:
            bank = data[len(prefix)]
            if 0 <= bank <= self._config.bank.max_bank:
                self.current_bank = bank
                return True
        return False
