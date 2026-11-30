{
  lib,
  python3Packages,
}:

python3Packages.buildPythonApplication {
  pname = "weather-cli";
  version = "0.1.0";
  pyproject = true;

  src = lib.cleanSource ../.;

  build-system = [ python3Packages.hatchling ];

  nativeCheckInputs = [ python3Packages.pytestCheckHook ];

  pythonImportsCheck = [ "weather" ];

  meta = {
    description = "Hour-by-hour weather for anywhere, in plain text, from Open-Meteo";
    license = lib.licenses.mit;
    mainProgram = "weather";
    platforms = lib.platforms.all;
  };
}
