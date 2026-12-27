# Lattice for Windows x64

[Download Lattice 1.0.0](https://github.com/KirtusJ/Lattice/raw/main/downloads/Lattice-1.0.0-x64.msi) · [SHA-256](SHA256SUMS) · [Build the installer](../ports/msi/README.md) · [Test record](../audit/delivery/README.md)

The MSI includes Python, SQLite, Humboldt, the native graph engine, the First Light example, local browser assets and both field guides. You need a 64-bit Windows PC, local NTFS storage and a modern browser. The installer works offline. No development tools or separate runtime installation are required.

1. Check the installer against the [recorded digest](SHA256SUMS). This build is unsigned. A matching hash establishes file identity against a trusted copy of the digest. It does not establish publisher identity. If security software blocks it, keep the protection active and report the exact detection and hash.
2. Double-click the MSI and install for your account. Choose **Lattice** from Start. The workbench opens in your default browser on a free loopback port. If it does not open, copy the URL from the Lattice console.
3. Leave the console open while editing. Press Ctrl+C there to stop the local server before repairing, upgrading or removing the app.

The program installs in `%LOCALAPPDATA%\Programs\Lattice`. Your default workspace lives separately in `%LOCALAPPDATA%\lattice\workspace.sqlite`. Use **Workspace data** for a complete JSON export. Close other writers and keep a backup before upgrading. Remove Lattice through Windows Installed apps. The installer leaves workspaces outside its installation folder in place.

## Command line

Check the download in PowerShell from the folder containing the MSI.

```powershell
Get-FileHash -Algorithm SHA256 .\Lattice-1.0.0-x64.msi
```

For commands in the other guides, the installed equivalent of `./lattice` uses the private interpreter. No PATH change is needed.

```powershell
$app = Join-Path $env:LOCALAPPDATA 'Programs\Lattice'
& "$app\python\python.exe" "$app\lattice" --help
& "$app\python\python.exe" "$app\lattice" verify
```

To open this workspace on Tailorbird OS, export to a fresh path and transfer the completed JSON. See [Move a workspace](../docs/platforms.md#move-a-workspace).
