# nix
{
  description = "BF2 django-cms website";

  inputs = {
    nixpkgs.url = "github:nixos/nixpkgs/nixos-unstable";

    pyproject-nix = {
      url = "github:pyproject-nix/pyproject.nix";
      inputs.nixpkgs.follows = "nixpkgs";
    };

    uv2nix = {
      url = "github:pyproject-nix/uv2nix";
      inputs.pyproject-nix.follows = "pyproject-nix";
      inputs.nixpkgs.follows = "nixpkgs";
    };

    pyproject-build-systems = {
      url = "github:pyproject-nix/build-system-pkgs";
      inputs.pyproject-nix.follows = "pyproject-nix";
      inputs.uv2nix.follows = "uv2nix";
      inputs.nixpkgs.follows = "nixpkgs";
    };
  };

  outputs =
    {
      nixpkgs,
      pyproject-nix,
      uv2nix,
      pyproject-build-systems,
      ...
    }:
    let
      inherit (nixpkgs) lib;
      forAllSystems = lib.genAttrs lib.systems.flakeExposed;

      workspace = uv2nix.lib.workspace.loadWorkspace { workspaceRoot = ./.; };

      overlay = workspace.mkPyprojectOverlay {
        sourcePreference = "wheel";
      };

      editableOverlay = workspace.mkEditablePyprojectOverlay {
        root = "$REPO_ROOT";
      };

      # These packages lack a usable wheel on some platforms (rjsmin and
      # rcssmin only ship Linux wheels, libsass's arm64 macOS wheel targets a
      # newer macOS than nixpkgs), so they are built from sdist there, which
      # needs setuptools.
      buildSystemOverrides =
        final: prev:
        lib.genAttrs [ "rjsmin" "rcssmin" "libsass" ] (
          name:
          prev.${name}.overrideAttrs (old: {
            nativeBuildInputs = old.nativeBuildInputs ++ final.resolveBuildSystem { setuptools = [ ]; };
          })
        );

      # Several djangocms plugins (and django-mail-template) wrongly ship a
      # top-level `tests` package in their wheels, which collide in the venv.
      venvIgnoreCollisions = [ "lib/python*/site-packages/tests/*" ];

      pythonSets = forAllSystems (
        system:
        let
          pkgs = nixpkgs.legacyPackages.${system};
          python = pkgs.python314;
        in
        (pkgs.callPackage pyproject-nix.build.packages {
          inherit python;
        }).overrideScope
          (
            lib.composeManyExtensions [
              pyproject-build-systems.overlays.wheel
              overlay
              buildSystemOverrides
            ]
          )
      );

    in
    {
      devShells = forAllSystems (
        system:
        let
          pkgs = nixpkgs.legacyPackages.${system};
          pythonSet = pythonSets.${system}.overrideScope editableOverlay;
          virtualenv = (pythonSet.mkVirtualEnv "bf2-www-dev-env" workspace.deps.all).overrideAttrs (_: {
            inherit venvIgnoreCollisions;
          });
        in
        {
          default = pkgs.mkShell {
            packages = with pkgs; [
              virtualenv
              gettext
              uv
              flyctl
              openssl
              httpie
            ] ++ lib.optionals stdenv.isLinux [
              # Not available / broken on Darwin in nixpkgs
              gtranslator
              poedit
              # GCC runtime for dynamically loaded wheels
              stdenv.cc.cc.lib
              gcc
            ];
            env = {
              UV_NO_SYNC = "1";
              UV_PYTHON = pythonSet.python.interpreter;
              UV_PYTHON_DOWNLOADS = "never";
            };
            shellHook = ''
              unset PYTHONPATH
              export REPO_ROOT=$(git rev-parse --show-toplevel)
            '';
          };
        }
      );

      packages = forAllSystems (system: {
        default = (pythonSets.${system}.mkVirtualEnv "bf2-www-env" workspace.deps.default).overrideAttrs (_: {
          inherit venvIgnoreCollisions;
        });
      });
    };
}
