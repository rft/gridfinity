{ pkgs, ... }:

{
  languages.python = {
    enable = true;
    version = "3.12";
    uv = {
      enable = true;
      sync.enable = true;
    };
  };

  packages = [
    pkgs.mesa
    pkgs.libglvnd
    pkgs.libx11
    pkgs.libxrender
    pkgs.expat
    pkgs.zlib
  ];
}
