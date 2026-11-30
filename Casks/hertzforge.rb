# The desktop app as a Homebrew cask, tapped from this repository:
#
#   brew tap hertzforge/hertzforge https://github.com/Hertzforge/Hertzforge
#   brew install --cask hertzforge
#
# It downloads the signed, notarized image for the Mac's architecture through
# releases/latest/download, the same stable names the site links
# (docs/desktop-app.md, "Releasing"), so it needs no change per release. That
# is why the version is :latest and the checksum unchecked: the newest image
# differs from release to release, and a pinned checksum would need a commit
# to main after every tag. The image itself is signed and notarized, and
# Homebrew's Gatekeeper check assesses it on install.
# tools/tests/test_homebrew_cask.py holds the names, the bundle identifier and
# the oldest macOS here to the ones the build uses.
cask "hertzforge" do
  arch arm: "AppleSilicon", intel: "Intel"

  version :latest
  sha256 :no_check

  url "https://github.com/Hertzforge/Hertzforge/releases/latest/download/Hertzforge-macOS-#{arch}.dmg",
      verified: "github.com/Hertzforge/Hertzforge/"
  name "Hertzforge"
  desc "Structural dynamics testing, from data acquisition to analysis"
  homepage "https://hertzforge.com/"

  # Check for Updates, in the command palette, replaces the app in place.
  auto_updates true
  depends_on macos: ">= :big_sur"

  app "Hertzforge.app"

  # The app's own settings, logs and web view storage. The run data folder
  # (the default in the home folder, or one the user chose) holds test data
  # and is never removed.
  zap trash: [
    "~/Library/Application Support/org.hertzforge.app",
    "~/Library/Caches/org.hertzforge.app",
    "~/Library/Logs/org.hertzforge.app",
    "~/Library/Preferences/org.hertzforge.app.plist",
    "~/Library/Saved Application State/org.hertzforge.app.savedState",
    "~/Library/WebKit/org.hertzforge.app",
  ]
end
