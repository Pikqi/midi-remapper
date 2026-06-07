import argparse
import sys
from pathlib import Path

import mido

from .config import load_config
from .remapper import MidiRemapper


def list_ports() -> None:
    inputs = mido.get_input_names()
    if inputs:
        print("Available input ports:")
        for name in inputs:
            print(f"  {name}")
    else:
        print("No input ports available.")


def find_input_port(name_substring: str) -> str | None:
    ports = mido.get_input_names()
    matches = [p for p in ports if name_substring.lower() in p.lower()]
    if len(matches) == 1:
        return matches[0]
    if len(matches) == 0:
        print(f"No input port matching '{name_substring}'", file=sys.stderr)
        return None
    print(f"Ambiguous port match for '{name_substring}':", file=sys.stderr)
    for m in matches:
        print(f"  {m}", file=sys.stderr)
    return None


def main() -> None:
    parser = argparse.ArgumentParser(description="MIDI CC remapper")
    parser.add_argument("-c", "--config", default="config.toml", help="Path to config file")
    parser.add_argument("-l", "--list-ports", action="store_true", help="List available MIDI ports")
    parser.add_argument("-i", "--input", default=None, help="Override input port name")
    args = parser.parse_args()

    config = load_config(Path(args.config))
    remapper = MidiRemapper(config)

    mido.set_backend("mido.backends.rtmidi")

    if args.list_ports:
        list_ports()
        return

    input_name = args.input or config.input.port_name
    if not input_name:
        print(
            "No input port specified. Use --input or set input.port_name in config.",
            file=sys.stderr,
        )
        print(file=sys.stderr)
        list_ports()
        sys.exit(1)

    port_name = find_input_port(input_name)
    if not port_name:
        sys.exit(1)

    try:
        inport = mido.open_input(port_name)
    except OSError as e:
        print(f"Could not open input port '{port_name}': {e}", file=sys.stderr)
        sys.exit(1)

    try:
        outport = mido.open_output(config.output.port_name, virtual=True)
    except OSError as e:
        print(
            f"Could not create virtual output port '{config.output.port_name}': {e}",
            file=sys.stderr,
        )
        inport.close()
        sys.exit(1)

    print(f"Input:  {port_name}")
    print(f"Output: {config.output.port_name} (virtual)")
    print(f"Bank:   {remapper.current_bank}")
    print("Press Ctrl+C to stop")

    try:
        for msg in inport:
            if msg.type == "control_change":
                result = remapper.remap_cc(msg.control, msg.value, msg.channel)
                if result is not None:
                    new_cc, new_value, new_channel = result
                    outport.send(
                        mido.Message(
                            "control_change", channel=new_channel, control=new_cc, value=new_value
                        )
                    )
                else:
                    outport.send(msg)
            elif msg.type == "sysex":
                if remapper.handle_sysex(msg.data):
                    print(f"Bank changed to: {remapper.current_bank}")
                else:
                    outport.send(msg)
            else:
                outport.send(msg)
    except KeyboardInterrupt:
        pass
    finally:
        inport.close()
        outport.close()
        print("\nStopped.")


if __name__ == "__main__":
    main()
