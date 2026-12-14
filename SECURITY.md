# Security and privacy

Chemistry Helper calculates locally. It does not collect analytics, check for updates, or require accounts. Following a reference link opens the system URL handler. Building from source needs either the official release archive on disk or a download from GitHub.

Preferences and favorites are stored in the user's XDG configuration and data directories. CSV export writes the current numerical snapshot to a location selected by the user. Exported files contain the chosen substances and values. Review them before sharing.

Catalog keys and numerical ranges are checked in both the UI process and the calculation worker. The worker runs with isolated Python imports, a private temporary directory and resource limits. A separate process limits the effect of calculation failures. It does not provide an OS security sandbox. Checksums detect damaged assets, but cannot authenticate an entire modified installation.

Use trusted source archives, maintain your distribution or Flatpak runtime, and run as a regular user. The desktop launcher installer rejects privileged installation. For a suspected security issue, use GitHub's private vulnerability reporting feature when enabled. If unavailable, request a private contact through an issue without including exploit details, private files or sensitive data.
