# Packaging and release checks

The application ID is `io.github.wellenby.chemistry-helper`. It corresponds to the planned GitHub project `wellenby/chemistry-helper`. The ID is shared by GTK, the launcher, AppStream and the installed icon.

## Source and runtime files

Track the source tree, including the original USGS data, the modified database, the corresponding notice and all screenshots. Keep compiler outputs out of version control. The engine is built for the target system. Run the tests after building.

```sh
sh tools/build_engine.sh /path/to/iphreeqc-3.9.0-17591.tar.gz
sh tools/verify.sh
```

With a fresh empty directory, the following command stages a relocatable installation. It writes the executable in `bin`, private application files in `lib/chemistry-helper`, and desktop metadata, icons and licenses in `share`.

```sh
/usr/bin/python3 -IB tools/install_tree.py "$PWD/build/stage"
"$PWD/build/stage/bin/chemistry-helper" --version
```

The Python launcher resolves its installation directory from its own path. It uses the system Python in isolated mode. The packaged shared library must match the generated digest. Post-processing the ELF after the digest is recorded will invalidate it. Test the final package by opening **Mixing** and checking that it displays a result.

## Before tagging a release

1. Confirm the repository name, the license of each contribution and the release date. Keep the version in the application and AppStream synchronized.
2. Run the workflow from a clean checkout. Check the GTK window and CSV export on a real Wayland session. Try both a new target and cancellation. Close the app during a write, reopen it and inspect the file and preferences.
3. For an independent Flatpak build, test GNOME integration on a clean user account. Check that the app has no network or general home directory permission. Open an external reference, save a CSV through the desktop portal, reopen the app and test removal.
4. AppStream references the screenshots in a version tag. Once the public tag exists, run `appstreamcli validate --strict data/*.metainfo.xml` with networking available. Check the website, issue tracker and all screenshot URLs. Offline validation cannot confirm those addresses.

## Distribution

An independently built Flatpak bundle is suitable for local testing. It does not imply store approval. The repository does not include a Flathub submission manifest. Consult the current [Flathub requirements](https://docs.flathub.org/docs/for-app-authors/requirements) and [submission instructions](https://docs.flathub.org/docs/for-app-authors/submission) before considering distribution there. They cover development history, disclosure of generated material, human authorship of the submission manifest, and manual submission and review.
