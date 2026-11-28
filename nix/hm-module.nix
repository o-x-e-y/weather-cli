{
  config,
  lib,
  pkgs,
  ...
}:
let
  cfg = config.programs.weather;

  env =
    lib.optionalAttrs (cfg.homeFile != null) { WEATHER_HOME_FILE = cfg.homeFile; }
    // lib.optionalAttrs (cfg.placesFile != null) { WEATHER_PLACES_FILE = cfg.placesFile; };

  # Wrapped rather than exported as session variables, so the settings reach the
  # binary whatever starts it: a login shell, Claude Code, a systemd unit.
  wrapped = pkgs.symlinkJoin {
    name = "${cfg.package.name}-wrapped";
    paths = [ cfg.package ];
    nativeBuildInputs = [ pkgs.makeWrapper ];
    postBuild = ''
      wrapProgram $out/bin/weather ${
        lib.concatStrings (lib.mapAttrsToList (k: v: " --set-default ${k} ${lib.escapeShellArg v}") env)
      }
    '';
  };
in
{
  options.programs.weather = {
    enable = lib.mkEnableOption "the weather CLI";

    package = lib.mkOption {
      type = lib.types.package;
      default = pkgs.weather-cli;
      defaultText = lib.literalExpression "pkgs.weather-cli";
      description = ''
        The package to install. The default needs this flake's
        `overlays.default` in `nixpkgs.overlays`.
      '';
    };

    homeFile = lib.mkOption {
      type = lib.types.nullOr lib.types.str;
      default = null;
      example = "/run/secrets/home-weather";
      description = ''
        File holding `lat,lon` for `home`, the default location, passed as
        $WEATHER_HOME_FILE. A path string, so it never enters the store.
      '';
    };

    placesFile = lib.mkOption {
      type = lib.types.nullOr lib.types.str;
      default = null;
      example = "/run/secrets/weather-places";
      description = ''
        File with one `name lat,lon` per line, the names `-l` accepts before
        it geocodes, passed as $WEATHER_PLACES_FILE.
      '';
    };
  };

  config = lib.mkIf cfg.enable {
    home.packages = [ wrapped ];
  };
}
