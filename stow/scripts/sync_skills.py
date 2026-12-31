#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.12"
# dependencies = []
# ///

import argparse
import subprocess
import sys
from pathlib import Path

SKILLS_REPO = Path("~/repos/skills").expanduser()
CURSOR_PLUGINS_REPO = Path("~/repos/cursor-plugins").expanduser()
CURSOR_PLUGINS_URL = "https://github.com/cursor/plugins.git"
PSTACK_SKILLS_PATH = Path("pstack/skills")
PSTACK_ALLOWED_SKILL_NAMES = {
    "unslop",
    "statechart",
    "create-verification-skill",
    "maintain-verification-skill",
    "create-formal-verification-skill",
    "maintain-formal-verification-skill",
}
HUMANLAYER_SKILLS_REPO = Path("~/repos/humanlayer-skills").expanduser()
HUMANLAYER_SKILLS_URL = "https://github.com/humanlayer/skills.git"
SHOW_ME_PATH = Path("plugins/show-me/skills/show-me")
REMOTION_SKILLS_REPO = Path("~/repos/remotion-skills").expanduser()
REMOTION_SKILLS_URL = "https://github.com/remotion-dev/skills.git"
REMOTION_SKILL_PATH = Path("skills/remotion-best-practices")
TSTACK_SKILLS_REPO = Path("~/repos/tstack").expanduser()
TSTACK_SKILLS_URL = "https://github.com/t3dotgg/tstack.git"
HERDR_SKILLS_REPO = Path("~/repos/herdr-skills").expanduser()
HERDR_SKILLS_URL = "https://github.com/herdrdev/herdr.git"
HERDR_SKILL_PATH = Path("skills/herdr")
TARGET_DIR = Path("~/repos/cc-config/skills/sym_linked").expanduser()
CC_CONFIG_SKILLS_DIR = Path("~/repos/cc-config/skills").expanduser()
AGENTS_SOURCE = Path("~/repos/cc-config/global/AGENTS.md").expanduser()
SOURCE_DIRS = [
    SKILLS_REPO / "skills" / "engineering",
    SKILLS_REPO / "skills" / "productivity",
]
SOURCE_SKILLS = [
    HUMANLAYER_SKILLS_REPO / SHOW_ME_PATH,
    REMOTION_SKILLS_REPO / REMOTION_SKILL_PATH,
    TSTACK_SKILLS_REPO / "skills/catch-up",
    TSTACK_SKILLS_REPO / "skills/council",
    TSTACK_SKILLS_REPO / "skills/modernize",
    TSTACK_SKILLS_REPO / "skills/takeover",
    HERDR_SKILLS_REPO / HERDR_SKILL_PATH,
]
APP_SKILL_DIRS = [
    ("pi", Path("~/.pi/agent").expanduser(), Path("~/.pi/agent/skills").expanduser()),
    ("codex", Path("~/.codex").expanduser(), Path("~/.codex/skills").expanduser()),
    ("claude", Path("~/.claude").expanduser(), Path("~/.claude/skills").expanduser()),
    ("cursor", Path("~/.cursor").expanduser(), Path("~/.cursor/skills").expanduser()),
    ("opencode", Path("~/.config/opencode").expanduser(), Path("~/.config/opencode/skills").expanduser()),
    ("antigravity", Path("~/.gemini/config").expanduser(), Path("~/.gemini/config/skills").expanduser()),
]
APP_INSTRUCTION_LINKS = [
    ("codex", Path("~/.codex").expanduser(), Path("~/.codex/AGENTS.md").expanduser()),
    ("claude", Path("~/.claude").expanduser(), Path("~/.claude/CLAUDE.md").expanduser()),
    ("pi", Path("~/.pi/agent").expanduser(), Path("~/.pi/agent/AGENTS.md").expanduser()),
    ("antigravity", Path("~/.gemini").expanduser(), Path("~/.gemini/AGENTS.md").expanduser()),
    ("cursor", Path("~/.cursor").expanduser(), Path("~/.cursor/AGENTS.md").expanduser()),
    ("opencode", Path("~/.config/opencode").expanduser(), Path("~/.config/opencode/AGENTS.md").expanduser()),
]


def require_dir(path: Path, label: str) -> None:
    if not path.exists():
        raise RuntimeError(f"{label} does not exist: {path}")
    if not path.is_dir():
        raise RuntimeError(f"{label} is not a directory: {path}")


def set_sparse_checkout(repo: Path, sparse_path: Path) -> None:
    try:
        subprocess.run(
            [
                "git",
                "-C",
                str(repo),
                "sparse-checkout",
                "set",
                str(sparse_path),
            ],
            check=True,
        )
    except subprocess.CalledProcessError as error:
        raise RuntimeError(
            f"git sparse-checkout failed in {repo} for {sparse_path}"
        ) from error


def clone_sparse_repo(repo: Path, label: str, url: str, sparse_path: Path) -> None:
    if repo.exists():
        require_dir(repo, label)
    else:
        print(f"Cloning {url} into {repo}")
        try:
            subprocess.run(
                [
                    "git",
                    "clone",
                    "--filter=blob:none",
                    "--sparse",
                    url,
                    str(repo),
                ],
                check=True,
            )
        except subprocess.CalledProcessError as error:
            raise RuntimeError(f"git clone failed for {url}") from error

    set_sparse_checkout(repo, sparse_path)


def remove_excluded_pstack_links() -> None:
    skills_dir = (CURSOR_PLUGINS_REPO / PSTACK_SKILLS_PATH).resolve(strict=False)
    for target_path in sorted(TARGET_DIR.iterdir()):
        if not target_path.is_symlink():
            continue
        source_path = target_path.resolve(strict=False)
        if not source_path.is_relative_to(skills_dir):
            continue
        if target_path.name in PSTACK_ALLOWED_SKILL_NAMES:
            continue
        print(f"Removing excluded pstack skill link {target_path}")
        target_path.unlink()


def iter_pstack_skill_dirs() -> list[Path]:
    skills_dir = CURSOR_PLUGINS_REPO / PSTACK_SKILLS_PATH
    require_dir(skills_dir, "pstack skills directory")

    skill_dirs: list[Path] = []
    for source_path in sorted(skills_dir.iterdir()):
        if source_path.name not in PSTACK_ALLOWED_SKILL_NAMES:
            print(f"Skipping pstack skill {source_path.name}")
            continue
        if not source_path.is_dir() or not (source_path / "SKILL.md").is_file():
            continue
        skill_dirs.append(source_path)
    return skill_dirs


def pull_skills() -> None:
    require_dir(SKILLS_REPO, "Matt Pocock skills repo")
    clone_sparse_repo(
        CURSOR_PLUGINS_REPO,
        "Cursor plugins repo",
        CURSOR_PLUGINS_URL,
        PSTACK_SKILLS_PATH,
    )
    clone_sparse_repo(
        HUMANLAYER_SKILLS_REPO,
        "Humanlayer skills repo",
        HUMANLAYER_SKILLS_URL,
        SHOW_ME_PATH,
    )

    clone_sparse_repo(
        REMOTION_SKILLS_REPO,
        "Remotion skills repo",
        REMOTION_SKILLS_URL,
        REMOTION_SKILL_PATH,
    )

    clone_sparse_repo(
        TSTACK_SKILLS_REPO,
        "tstack skills repo",
        TSTACK_SKILLS_URL,
        Path("skills"),
    )

    clone_sparse_repo(
        HERDR_SKILLS_REPO,
        "Herdr skills repo",
        HERDR_SKILLS_URL,
        HERDR_SKILL_PATH,
    )

    for repo in [
        SKILLS_REPO,
        CURSOR_PLUGINS_REPO,
        HUMANLAYER_SKILLS_REPO,
        REMOTION_SKILLS_REPO,
        TSTACK_SKILLS_REPO,
        HERDR_SKILLS_REPO,
    ]:
        print(f"Pulling {repo}")
        try:
            subprocess.run(["git", "-C", str(repo), "pull", "--ff-only"], check=True)
        except subprocess.CalledProcessError as error:
            raise RuntimeError(f"git pull failed in {repo}") from error


def symlink_skills() -> None:
    for source_dir in SOURCE_DIRS:
        require_dir(source_dir, "source skills directory")
    for source_skill in SOURCE_SKILLS:
        require_dir(source_skill, "source skill directory")

    candidates: list[Path] = []
    for source_dir in SOURCE_DIRS:
        for source_path in sorted(source_dir.iterdir()):
            if source_path.is_dir():
                candidates.append(source_path)

    candidates.extend(SOURCE_SKILLS)
    candidates.extend(iter_pstack_skill_dirs())

    try:
        hunk_skill_result = subprocess.run(
            ["hunk", "skill", "path"],
            check=True,
            capture_output=True,
            text=True,
        )
    except FileNotFoundError:
        print("Skipping hunk: executable not found in PATH")
    except subprocess.CalledProcessError as error:
        raise RuntimeError("hunk skill path failed") from error
    else:
        hunk_skill_files = []
        for output_line in hunk_skill_result.stdout.splitlines():
            candidate = Path(output_line.strip()).expanduser()
            if candidate.is_file() and candidate.name == "SKILL.md":
                hunk_skill_files.append(candidate)

        if len(hunk_skill_files) != 1:
            raise RuntimeError(
                f"hunk returned invalid skill path: {hunk_skill_result.stdout.strip()}"
            )
        candidates.append(hunk_skill_files[0].parent)

    TARGET_DIR.mkdir(parents=True, exist_ok=True)
    remove_excluded_pstack_links()
    print(f"Syncing skills into {TARGET_DIR}")

    created = 0
    replaced = 0
    unchanged = 0

    source_paths: list[Path] = []
    seen_names: set[str] = set()
    for source_path in candidates:
        if source_path.name in seen_names:
            print(f"Skipping duplicate skill name {source_path.name}: {source_path}")
            continue
        seen_names.add(source_path.name)
        source_paths.append(source_path)

    for source_path in source_paths:
        target_path = TARGET_DIR / source_path.name
        if target_path.is_symlink():
            if target_path.resolve(strict=False) == source_path:
                unchanged += 1
                continue
            print(f"Relinking {target_path.name}: {target_path} -> {source_path}")
            target_path.unlink()
            replaced += 1
        elif target_path.exists():
            raise RuntimeError(f"target exists and is not a symlink: {target_path}")
        else:
            print(f"Linking {target_path.name}: {target_path} -> {source_path}")
            created += 1

        target_path.symlink_to(source_path)

    print(
        "Done: "
        f"{created} created, "
        f"{replaced} replaced, "
        f"{unchanged} unchanged"
    )


def iter_cc_config_skill_dirs() -> list[Path]:
    require_dir(CC_CONFIG_SKILLS_DIR, "cc-config skills directory")

    skill_dirs: list[Path] = []
    stack = [CC_CONFIG_SKILLS_DIR]
    seen_real_dirs: set[Path] = set()

    while stack:
        current_dir = stack.pop()
        real_dir = current_dir.resolve(strict=False)
        if real_dir in seen_real_dirs:
            continue
        seen_real_dirs.add(real_dir)

        if (current_dir / "SKILL.md").is_file():
            skill_dirs.append(current_dir)
            continue

        for child in sorted(current_dir.iterdir(), reverse=True):
            if child.name == "backups":
                continue
            if child.is_dir():
                stack.append(child)

    return sorted(skill_dirs, key=lambda path: path.relative_to(CC_CONFIG_SKILLS_DIR).parts)


def skill_priority(path: Path) -> tuple[int, tuple[str, ...]]:
    parts = path.relative_to(CC_CONFIG_SKILLS_DIR).parts
    if len(parts) == 1:
        return (0, parts)
    if parts[0] in {"personal_dev", "personal_other"}:
        return (1, parts)
    if parts[0] == ".system":
        return (2, parts)
    if parts[0] == "sym_linked":
        return (3, parts)
    return (4, parts)


def flat_skill_sources(skill_dirs: list[Path]) -> tuple[list[Path], list[tuple[str, Path, Path]]]:
    chosen: dict[str, Path] = {}
    duplicates: list[tuple[str, Path, Path]] = []

    for source_path in sorted(skill_dirs, key=skill_priority):
        skill_name = source_path.name
        if skill_name in chosen:
            duplicates.append((skill_name, source_path, chosen[skill_name]))
            continue
        chosen[skill_name] = source_path

    return (list(chosen.values()), duplicates)


def prepare_app_skills_dir(app_name: str, app_skills_dir: Path) -> bool:
    if app_skills_dir.is_symlink():
        if app_skills_dir.resolve(strict=False) != CC_CONFIG_SKILLS_DIR:
            print(
                f"Skipping {app_name}: "
                f"skills directory is a symlink to {app_skills_dir.readlink()}"
            )
            return False

        print(
            f"Converting {app_name}: "
            f"replacing skills root symlink with flat directory: {app_skills_dir}"
        )
        app_skills_dir.unlink()

    if app_skills_dir.exists() and not app_skills_dir.is_dir():
        print(f"Skipping {app_name}: skills path is not a directory: {app_skills_dir}")
        return False

    app_skills_dir.mkdir(parents=True, exist_ok=True)
    return True


def sync_one_skill(source_path: Path, target_path: Path) -> str:

    if target_path.is_symlink():
        if target_path.readlink() == source_path:
            return "unchanged"
        print(f"Relinking {target_path}: {target_path.readlink()} -> {source_path}")
        target_path.unlink()
        target_path.symlink_to(source_path)
        return "replaced"

    if target_path.exists():
        print(f"Skipping {target_path}: exists and is not a symlink")
        return "skipped"

    print(f"Linking {target_path} -> {source_path}")
    target_path.symlink_to(source_path)
    return "created"


def sync_instruction_links(*, check: bool = False) -> bool:
    if not AGENTS_SOURCE.is_file():
        raise RuntimeError(f"agents source file does not exist: {AGENTS_SOURCE}")

    pending = []
    conflicts = []
    for app_name, app_dir, target in APP_INSTRUCTION_LINKS:
        if not app_dir.exists() and not app_dir.is_symlink():
            print(f"Skipping {app_name}: app directory does not exist: {app_dir}")
        elif not app_dir.is_dir():
            conflicts.append(app_dir)
        elif target.is_symlink() and target.resolve() == AGENTS_SOURCE.resolve():
            print(f"OK {target} -> {AGENTS_SOURCE}")
        elif target.is_symlink():
            print(f"Wrong link {target}: {target.readlink()} -> {AGENTS_SOURCE}")
            pending.append(target)
        elif target.exists():
            conflicts.append(target)
        else:
            print(f"Missing {target} -> {AGENTS_SOURCE}")
            pending.append(target)

    for path in conflicts:
        print(f"Conflict: {path} is not a link. Move it aside, then rerun sync_skills", file=sys.stderr)
    if check:
        return not (conflicts or pending)
    for target in pending:
        target.unlink(missing_ok=True)
        target.symlink_to(AGENTS_SOURCE)
        print(f"Linked {target}")
    return not conflicts


def remove_stale_top_level_links(app_skills_dir: Path, desired_names: set[str]) -> int:
    removed = 0

    for target_path in sorted(app_skills_dir.iterdir()):
        if not target_path.is_symlink():
            continue
        if target_path.name in desired_names:
            continue

        # Preserve skills installed independently (e.g. Omarchy's Pi skills).
        if not target_path.readlink().is_relative_to(CC_CONFIG_SKILLS_DIR):
            continue

        print(f"Removing stale skill link {target_path}: {target_path.readlink()}")
        target_path.unlink()
        removed += 1

    return removed


def prune_empty_parents(path: Path, root: Path) -> None:
    current_path = path
    while current_path != root:
        try:
            current_path.rmdir()
        except OSError:
            return
        current_path = current_path.parent


def cleanup_nested_skill_links(app_skills_dir: Path) -> int:
    removed = 0

    for group_name in [".system", "personal_dev", "personal_other", "sym_linked"]:
        group_path = app_skills_dir / group_name
        if group_path.is_symlink():
            continue
        if not group_path.is_dir():
            continue

        for target_path in sorted(group_path.iterdir()):
            if not target_path.is_symlink():
                continue

            print(f"Removing nested skill link {target_path}: {target_path.readlink()}")
            target_path.unlink()
            removed += 1

        prune_empty_parents(group_path, app_skills_dir)

    return removed


def sync_app_skill_dirs() -> None:
    skill_dirs = iter_cc_config_skill_dirs()
    flat_skill_dirs, duplicates = flat_skill_sources(skill_dirs)
    desired_names = {source_path.name for source_path in flat_skill_dirs}
    print(f"Found {len(skill_dirs)} cc-config skills; syncing {len(flat_skill_dirs)} flat names")

    for skill_name, skipped_path, kept_path in duplicates:
        print(f"Skipping duplicate flat name {skill_name}: {skipped_path} (kept {kept_path})")

    for app_name, app_dir, app_skills_dir in APP_SKILL_DIRS:
        if not app_dir.exists():
            print(f"Skipping {app_name}: app directory does not exist: {app_dir}")
            continue
        if not app_dir.is_dir():
            print(f"Skipping {app_name}: app path is not a directory: {app_dir}")
            continue
        if not prepare_app_skills_dir(app_name, app_skills_dir):
            continue

        print(f"Syncing flat cc-config skills into {app_skills_dir}")
        stale_removed = remove_stale_top_level_links(app_skills_dir, desired_names)

        counts = {
            "created": 0,
            "replaced": 0,
            "unchanged": 0,
            "skipped": 0,
        }

        for source_path in flat_skill_dirs:
            target_path = app_skills_dir / source_path.name
            result = sync_one_skill(source_path, target_path)
            counts[result] += 1

        nested_removed = cleanup_nested_skill_links(app_skills_dir)

        print(
            f"{app_name} done: "
            f"{counts['created']} created, "
            f"{counts['replaced']} replaced, "
            f"{counts['unchanged']} unchanged, "
            f"{counts['skipped']} skipped, "
            f"{stale_removed} stale links removed, "
            f"{nested_removed} nested links removed"
        )


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Link shared instructions and sync skills.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--instructions-only", action="store_true", help="link instructions without updating skills")
    mode.add_argument("--check", action="store_true", help="audit instruction links only, without writes or Git")
    args = parser.parse_args(argv)
    linked = sync_instruction_links(check=args.check)
    if not (args.instructions_only or args.check):
        require_dir(CC_CONFIG_SKILLS_DIR, "cc-config skills directory")
        pull_skills()
        symlink_skills()
        sync_app_skill_dirs()
    return 0 if linked else 1


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("error: interrupted", file=sys.stderr)
        raise SystemExit(130)
    except (OSError, RuntimeError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        raise SystemExit(1)
