{ ... }:
{
  imports = [
    ./cosmic-desktop
    ./alacritty.nix
    # ./bat.nix
    # ./chromium.nix
    ./eza.nix # красивый вывод папок и файлов
    ./flameshot.nix
    ./fzf.nix
    ./file-manager.nix
    ./document-openers.nix
    ./genoffice.nix
    ./codex-desktop.nix
    ./opencode-default.nix
    ./git.nix
    ./google-chrome.nix
    ./google-drive.nix
    ./gpg.nix
    ./hyprland
    ./lazygit.nix
    ./atuin.nix
    ./command-cheatsheets.nix
    # ./obsidian.nix
    ./sshAgent.nix
    ./starship.nix
    ./stylix.nix
    ./tmux.nix
    ./zathura.nix # PDF reader
    ./zsh.nix
    ./zsh-vim.nix
    ./zoxide.nix
    ./nvim-config
    ./nix-gc.nix
  ];
}
