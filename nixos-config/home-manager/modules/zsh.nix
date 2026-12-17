{ config, lib, ... }: {
  programs.zsh = {
    enable = true;
    enableCompletion = true;
    autosuggestion.enable = true;
    syntaxHighlighting.enable = true;

    shellAliases =
      let
      flakeDir = "~/flake";
        nixosDir = lib.escapeShellArg "${config.home.homeDirectory}/Nixos/nixos-config";
    in
    {
      nrs = "nix flake update nixpkgs-amnezia && sudo nixos-rebuild switch --flake .#$(hostname)";
      nrsx = "nix flake update nixpkgs-amnezia --flake ${nixosDir} && sudo env NIXOS_SECRETS_PATH=${nixosDir}/secrets.nix nixos-rebuild switch --flake ${nixosDir}#$(hostname) --impure";
      upd = "ip a";
      hms = "home-manager switch --flake ~/Nixos/nixos-config/#admsys";
      pkgs = "nvim ${flakeDir}/nixos/packages.nix";

      v = "nvim";
      se = "sudoedit";
      microfetch = "microfetch && echo";

      gs = "git status";
      ga = "git add";
      gc = "git commit";
      gP = "git push";
      gf = "git fetch";
      gp = "git pull";

      ".." = "cd ..";
    };

    history.size = 10000;
    history.path = "${config.xdg.dataHome}/zsh/history";

    initContent = lib.mkMerge [
      (lib.mkOrder 1000 ''
# Start Tmux automatically if not already running. No Tmux in TTY
      if [ -z "$TMUX" ] && [ -n "$DISPLAY" ] && [ "$TERM_PROGRAM" != "vscode" ]; then
        tmux attach-session -t default || tmux new-session -s default
          fi

# Start UWSM
          if uwsm check may-start > /dev/null && uwsm select; then
            exec systemd-cat -t uwsm_start uwsm start default
              fi
      '')

      (lib.mkOrder 1500 ''
        # Основные сочетания редактирования. Задача 054: режим Vim
        # подключается позже и сохраняет эти клавиши в своих картах.
        bindkey -e
        # Задача 036: Delete из Alacritty, VS Code, Tmux и консоли Linux.
        bindkey '^[[3~' delete-char
        zmodload zsh/terminfo
        if (( $+terminfo[kdch1] )); then
          bindkey "$terminfo[kdch1]" delete-char
        fi
        bindkey '^U' backward-kill-line
        bindkey '^[[1;5D' backward-word
        bindkey '^[[1;5C' forward-word
        bindkey '^[[5D' backward-word
        bindkey '^[[5C' forward-word
      '')
    ];
  };
}
