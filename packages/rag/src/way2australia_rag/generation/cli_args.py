"""Generation arguments shared by `make ask` and `make eval-generation`.

Spec 015 R4. `retrieval/cli_args.py` holds the retrieval arguments; this module
holds the generation-only `--prompt-version` so both CLIs parse it the same way.
"""

import argparse


def prompt_version(value: str) -> int:
    """argparse ``type`` for ``--prompt-version``: an integer of 1 or more."""
    try:
        parsed = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError(
            "a prompt version is an integer of 1 or more"
        ) from None
    if parsed < 1:
        raise argparse.ArgumentTypeError("a prompt version is an integer of 1 or more")
    return parsed


def add_prompt_version_argument(parser: argparse.ArgumentParser) -> None:
    """``--prompt-version N``: select prompt `<id>` vN instead of the config's."""
    parser.add_argument(
        "--prompt-version",
        type=prompt_version,
        default=None,
        help=(
            "prompt version for the prompt id in the generation config "
            "(default: prompt.version in config/generation.yaml)"
        ),
    )
