from dataclasses import dataclass, field
from pathlib import Path
import tomllib


@dataclass
class InputConfig:
    port_name: str = ""


@dataclass
class OutputConfig:
    port_name: str = "MidiRemapper"


@dataclass
class Range:
    start: int
    end: int


@dataclass
class RemapConfig:
    offset: int = 9
    ranges: list[Range] = field(default_factory=list)


@dataclass
class BankConfig:
    sysex_prefix: list[int] = field(default_factory=list)
    max_bank: int = 3
    default_bank: int = 0


@dataclass
class Config:
    input: InputConfig
    output: OutputConfig
    remap: RemapConfig
    bank: BankConfig


def load_config(path: Path) -> Config:
    with open(path, "rb") as f:
        data = tomllib.load(f)

    input_cfg = InputConfig(
        port_name=data.get("input", {}).get("port_name", ""),
    )
    output_cfg = OutputConfig(
        port_name=data.get("output", {}).get("port_name", "MidiRemapper"),
    )
    remap_data = data.get("remap", {})
    remap_cfg = RemapConfig(
        offset=remap_data.get("offset", 9),
        ranges=[Range(r[0], r[1]) for r in remap_data.get("ranges", [])],
    )
    bank_data = data.get("bank", {})
    bank_cfg = BankConfig(
        sysex_prefix=bank_data.get("sysex_prefix", []),
        max_bank=bank_data.get("max_bank", 3),
        default_bank=bank_data.get("default_bank", 0),
    )
    return Config(input=input_cfg, output=output_cfg, remap=remap_cfg, bank=bank_cfg)
