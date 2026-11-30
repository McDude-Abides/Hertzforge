"""The Homebrew cask (Casks/hertzforge.rb) names what the release build makes.
The cask downloads the Mac images by the stable names the desktop workflow
gives them, installs the app the bundle names, and cleans up the folders
named after its identifier; each is written by hand in two places, and a
rename in one would break `brew install` without failing anything else.
Each check also runs on a planted difference that must trip it, since a
check that cannot fail proves nothing."""

from __future__ import annotations

import json
import pathlib
import re

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
CASK = ROOT / 'Casks' / 'hertzforge.rb'
WORKFLOW = ROOT / '.github' / 'workflows' / 'desktop.yml'
TAURI = ROOT / 'desktop' / 'tauri.conf.json'

#: macOS major versions by the symbol Homebrew's `depends_on macos:` takes
MACOS_SYMBOLS = {11: 'big_sur', 12: 'monterey', 13: 'ventura', 14: 'sonoma',
                 15: 'sequoia', 26: 'tahoe'}


def cask_images(text: str) -> list[str]:
    """The image names the cask downloads: its URL with each `arch` value
    put in for `#{arch}`."""
    arch = re.search(r'^\s*arch arm: "([^"]+)", intel: "([^"]+)"', text, flags=re.MULTILINE)
    url = re.search(r'^\s*url "([^"]+)"', text, flags=re.MULTILINE)
    if arch is None or url is None:
        raise ValueError('the cask has no single arch line and url')
    name = url.group(1).rsplit('/', 1)[1]
    return sorted(name.replace('#{arch}', value) for value in arch.groups())


def released_images(text: str) -> list[str]:
    """The .dmg names the workflow's "Stable names" step renames the images to."""
    return sorted(set(re.findall(r'mv "\$f" (\S+\.dmg) ;;', text)))


def cask_app(text: str) -> str:
    match = re.search(r'^\s*app "([^"]+)"', text, flags=re.MULTILINE)
    if match is None:
        raise ValueError('the cask has no app line')
    return match.group(1)


def cask_zap_identifiers(text: str) -> set[str]:
    """The bundle identifier each zap path is named after."""
    zap = re.search(r'zap trash: \[(.*?)\]', text, flags=re.DOTALL)
    if zap is None:
        raise ValueError('the cask has no zap trash list')
    paths = re.findall(r'"([^"]+)"', zap.group(1))
    return {re.sub(r'\.(plist|savedState)$', '', p.rsplit('/', 1)[1]) for p in paths}


def cask_macos(text: str) -> str:
    match = re.search(r'depends_on macos: ">= :(\w+)"', text)
    if match is None:
        raise ValueError('the cask names no oldest macOS')
    return match.group(1)


def bundle_macos(conf: dict) -> str:
    """The Homebrew symbol for the oldest macOS the bundle declares."""
    major = int(conf['bundle']['macOS']['minimumSystemVersion'].split('.')[0])
    return MACOS_SYMBOLS[major]


@pytest.fixture(scope='module')
def cask() -> str:
    return CASK.read_text()


@pytest.fixture(scope='module')
def conf() -> dict:
    return json.loads(TAURI.read_text())


def test_cask_downloads_the_images_the_release_publishes(cask):
    released = released_images(WORKFLOW.read_text())
    assert released == ['Hertzforge-macOS-AppleSilicon.dmg', 'Hertzforge-macOS-Intel.dmg']
    assert cask_images(cask) == released


def test_cask_installs_the_app_the_bundle_names(cask, conf):
    assert cask_app(cask) == f"{conf['productName']}.app"


def test_cask_zaps_only_the_bundle_identifier(cask, conf):
    assert cask_zap_identifiers(cask) == {conf['identifier']}


def test_cask_oldest_macos_is_the_bundle_minimum(cask, conf):
    assert cask_macos(cask) == bundle_macos(conf)


def test_a_renamed_image_trips_the_check(cask):
    renamed = cask.replace('intel: "Intel"', 'intel: "Intel64"')
    assert cask_images(renamed) != released_images(WORKFLOW.read_text())


def test_a_renamed_app_trips_the_check(cask, conf):
    assert cask_app(cask.replace('"Hertzforge.app"', '"HertzForge.app"')) != \
        f"{conf['productName']}.app"


def test_a_foreign_zap_path_trips_the_check(cask, conf):
    planted = cask.replace('"~/Library/Caches/org.hertzforge.app"',
                           '"~/Library/Caches/org.hertzforge.dev"')
    assert cask_zap_identifiers(planted) != {conf['identifier']}


def test_a_raised_bundle_minimum_trips_the_check(cask, conf):
    raised = json.loads(json.dumps(conf))
    raised['bundle']['macOS']['minimumSystemVersion'] = '13.0'
    assert cask_macos(cask) != bundle_macos(raised)
