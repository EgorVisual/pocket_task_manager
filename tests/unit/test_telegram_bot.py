from telegram.bot import build_dispatcher
from telegram.router import router


EXPECTED_COMMANDS = {"cmd_start", "cmd_idea", "cmd_inbox", "cmd_project", "cmd_story", "cmd_move"}


def test_dispatcher_registers_command_handlers() -> None:
    build_dispatcher()

    registered = {handler.callback.__name__ for handler in router.message.handlers}

    assert registered == EXPECTED_COMMANDS
