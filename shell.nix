{ pkgs ? import <nixpkgs> {} }:

let
  linuxDeps = with pkgs; lib.optionals stdenv.isLinux [ alsa-lib stdenv.cc.cc.lib ];
  linuxHook = if pkgs.stdenv.isLinux then ''
    export LD_LIBRARY_PATH="${pkgs.alsa-lib}/lib:${pkgs.stdenv.cc.cc.lib}/lib:$LD_LIBRARY_PATH"
  '' else "";
in
pkgs.mkShell {
  buildInputs = with pkgs; [
    python312
    python312Packages.pip
    python312Packages.setuptools
    python312Packages.wheel
    pkg-config
    ninja
    meson
    cmake
    ruff
  ] ++ linuxDeps;

  shellHook = linuxHook + ''
    VENV=.venv
    if [ ! -d "$VENV" ]; then
      python3 -m venv "$VENV"
      source "$VENV/bin/activate"
      pip install -e ".[dev]"
    else
      source "$VENV/bin/activate"
    fi
  '';
}