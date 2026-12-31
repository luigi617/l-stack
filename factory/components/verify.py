from string.templatelib import Template


def verify_bullet(goal: str) -> Template:
    """How to run l-stack-verify; `goal` says what counts as done, e.g. "It must pass." """
    return t"""
        - Run `l-stack-verify`: it runs the build, typecheck, lint, and tests and prints
          only a summary plus failing lines; read the full log it points to only if the
          excerpt isn't enough. A `SKIP` means that check didn't run: install the tool,
          or report it as not run. {goal}
        """
