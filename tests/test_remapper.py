import pytest

from midi_remapper.config import BankConfig, Config, InputConfig, OutputConfig, Range, RemapConfig
from midi_remapper.remapper import MidiRemapper


@pytest.fixture
def config():
    return Config(
        input=InputConfig(port_name="test"),
        output=OutputConfig(port_name="test-out"),
        remap=RemapConfig(
            offset=9,
            ranges=[Range(3, 11), Range(14, 22), Range(23, 31)],
        ),
        bank=BankConfig(
            sysex_prefix=[0x42, 0x40, 0x00, 0x01, 0x04, 0x00, 0x5F, 0x4F],
            max_bank=3,
            default_bank=0,
        ),
    )


@pytest.fixture
def remapper(config):
    return MidiRemapper(config)


class TestRemapCC:
    def test_bank0_fader1(self, remapper):
        result = remapper.remap_cc(3, 64, 0)
        assert result == (3, 64, 0)

    def test_bank0_rotary1(self, remapper):
        result = remapper.remap_cc(14, 64, 0)
        assert result == (14, 64, 0)

    def test_bank0_button1(self, remapper):
        result = remapper.remap_cc(23, 127, 0)
        assert result == (23, 127, 0)

    def test_bank1_fader1(self, remapper):
        remapper.current_bank = 1
        result = remapper.remap_cc(3, 64, 0)
        assert result == (12, 64, 0)

    def test_bank2_fader1(self, remapper):
        remapper.current_bank = 2
        result = remapper.remap_cc(3, 64, 0)
        assert result == (21, 64, 0)

    def test_bank3_fader1(self, remapper):
        remapper.current_bank = 3
        result = remapper.remap_cc(3, 64, 0)
        assert result == (30, 64, 0)

    def test_bank3_button9(self, remapper):
        remapper.current_bank = 3
        result = remapper.remap_cc(31, 127, 0)
        assert result == (58, 127, 0)

    def test_non_remapped_cc_returns_none(self, remapper):
        result = remapper.remap_cc(1, 64, 0)
        assert result is None

    def test_cc12_not_in_range(self, remapper):
        result = remapper.remap_cc(12, 64, 0)
        assert result is None

    def test_cc13_not_in_range(self, remapper):
        result = remapper.remap_cc(13, 64, 0)
        assert result is None

    def test_preserves_channel(self, remapper):
        remapper.current_bank = 1
        result = remapper.remap_cc(3, 64, 5)
        assert result == (12, 64, 5)

    def test_preserves_value(self, remapper):
        remapper.current_bank = 2
        result = remapper.remap_cc(7, 100, 2)
        assert result == (25, 100, 2)

    def test_bank0_fader9(self, remapper):
        result = remapper.remap_cc(11, 0, 0)
        assert result == (11, 0, 0)

    def test_bank3_rotary9(self, remapper):
        remapper.current_bank = 3
        result = remapper.remap_cc(22, 64, 0)
        assert result == (49, 64, 0)


class TestHandleSysEx:
    def test_bank_change_to_0(self, remapper):
        remapper.current_bank = 2
        data = (0x42, 0x40, 0x00, 0x01, 0x04, 0x00, 0x5F, 0x4F, 0x00)
        result = remapper.handle_sysex(data)
        assert result is True
        assert remapper.current_bank == 0

    def test_bank_change_to_1(self, remapper):
        data = (0x42, 0x40, 0x00, 0x01, 0x04, 0x00, 0x5F, 0x4F, 0x01)
        result = remapper.handle_sysex(data)
        assert result is True
        assert remapper.current_bank == 1

    def test_bank_change_to_3(self, remapper):
        data = (0x42, 0x40, 0x00, 0x01, 0x04, 0x00, 0x5F, 0x4F, 0x03)
        result = remapper.handle_sysex(data)
        assert result is True
        assert remapper.current_bank == 3

    def test_unrelated_sysex(self, remapper):
        data = (0x7E, 0x04, 0x01)
        result = remapper.handle_sysex(data)
        assert result is False

    def test_bank_change_to_invalid(self, remapper):
        data = (0x42, 0x40, 0x00, 0x01, 0x04, 0x00, 0x5F, 0x4F, 0x05)
        result = remapper.handle_sysex(data)
        assert result is False

    def test_too_short_sysex(self, remapper):
        data = (0x42, 0x40)
        result = remapper.handle_sysex(data)
        assert result is False

    def test_prefix_mismatch(self, remapper):
        data = (0x42, 0x40, 0x00, 0xFF, 0x04, 0x00, 0x5F, 0x4F, 0x01)
        result = remapper.handle_sysex(data)
        assert result is False


class TestConfig:
    def test_load_config(self, tmp_path):
        config_file = tmp_path / "test.toml"
        config_file.write_text(
            """
[input]
port_name = "MyDevice"

[output]
port_name = "Remapped"

[remap]
offset = 9
ranges = [[3, 11], [14, 22], [23, 31]]

[bank]
sysex_prefix = [0x42, 0x40, 0x00, 0x01, 0x04, 0x00, 0x5F, 0x4F]
max_bank = 3
default_bank = 0
"""
        )
        from midi_remapper.config import load_config

        config = load_config(config_file)
        assert config.input.port_name == "MyDevice"
        assert config.output.port_name == "Remapped"
        assert config.remap.offset == 9
        assert len(config.remap.ranges) == 3
        assert config.remap.ranges[0] == Range(3, 11)
        assert config.bank.sysex_prefix == [0x42, 0x40, 0x00, 0x01, 0x04, 0x00, 0x5F, 0x4F]
        assert config.bank.max_bank == 3

    def test_remapper_with_loaded_config(self, tmp_path):
        config_file = tmp_path / "test.toml"
        config_file.write_text(
            """
[input]
port_name = "Test"

[output]
port_name = "Out"

[remap]
offset = 10
ranges = [[5, 10]]

[bank]
sysex_prefix = [0x42]
max_bank = 2
default_bank = 0
"""
        )
        from midi_remapper.config import load_config

        config = load_config(config_file)
        remapper = MidiRemapper(config)

        assert remapper.remap_cc(5, 64, 0) == (5, 64, 0)

        remapper.current_bank = 1
        assert remapper.remap_cc(5, 64, 0) == (15, 64, 0)

        assert remapper.remap_cc(3, 64, 0) is None