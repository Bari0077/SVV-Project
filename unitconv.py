"""unitconv: converts values between units of length, mass and temperature.

Implements docs/spec.md (Group 19 specification v2 with Group 05 clarifications C1-C20).
"""

import re
import sys
from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal, localcontext
from typing import NamedTuple

# ----------------------------------------------------------------- constants


class Unit(NamedTuple):
    """A unit: its category and its size text (None for temperature units)."""

    category: str
    size: str | None


class HistoryEntry(NamedTuple):
    """One history entry: printed line, VALUE as typed, FROM, TO and the N used."""

    text: str
    value: str
    from_name: str
    to_name: str
    decimals: int


TEMPERATURE = "temperature"
CATEGORIES = ("length", "mass", TEMPERATURE)

BUILTIN_UNITS = {
    "mm": Unit("length", "0.001"),
    "cm": Unit("length", "0.01"),
    "m": Unit("length", "1"),
    "km": Unit("length", "1000"),
    "in": Unit("length", "0.0254"),
    "ft": Unit("length", "0.3048"),
    "g": Unit("mass", "0.001"),
    "kg": Unit("mass", "1"),
    "lb": Unit("mass", "0.45359237"),
    "C": Unit(TEMPERATURE, None),
    "F": Unit(TEMPERATURE, None),
    "K": Unit(TEMPERATURE, None),
}
BASE_UNIT = {"length": "m", "mass": "kg"}

MIN_VALUE = {
    "length": Decimal("0"),
    "mass": Decimal("0"),
    TEMPERATURE: Decimal("-1000000"),
}
MAX_VALUE = Decimal("1000000")
ABSOLUTE_ZERO = {"C": Decimal("-273.15"), "F": Decimal("-459.67"), "K": Decimal("0")}
MAX_SIZE = Decimal("1000000")

DEFAULT_DECIMALS = 2
ROUNDING_PRECISION = 60
MAX_CUSTOM_UNITS = 10
MAX_HISTORY = 20

VALUE_PATTERN = r"-?(0|[1-9][0-9]{0,6})(\.[0-9]{1,2})?"
SIZE_PATTERN = r"(0|[1-9][0-9]{0,6})(\.[0-9]{1,8})?"
DECIMALS_PATTERN = r"[0-4]"
UNIT_NAME_PATTERN = r"[a-z]{1,8}"
HISTORY_ID_PATTERN = r"0|[1-9][0-9]{0,5}"
VALUE_START_PATTERN = r"-[0-9.]"

USAGE_LINE = "Usage: unitconv [-d N] VALUE FROM TO"
HELP_LINES = (
    USAGE_LINE,
    "       unitconv -f FILE",
    "       unitconv -l",
    "       unitconv -h",
    "Options:",
    "  -h       show this help",
    "  -l       list the available units",
    "  -d N     number of decimals of the result (0 to 4, default 2)",
    "  -f FILE  run the commands in FILE",
)
LIST_LINES = (
    ("length", "Length: mm cm m km in ft"),
    ("mass", "Mass: g kg lb"),
    (TEMPERATURE, "Temperature: C F K"),
)
COMMAND_HELP_LINES = (
    "Commands:",
    "  convert [-d N] VALUE FROM TO",
    "  unit add NAME CATEGORY SIZE",
    "  unit show NAME",
    "  unit update NAME SIZE",
    "  unit delete NAME",
    "  list",
    "  history",
    "  history delete ID",
    "  history redo [-d N] ID",
    "  history clear",
    "  help",
)

ERR_UNKNOWN_OPTION = "ERROR: unknown option {}"
ERR_REPEATED_DECIMALS = "ERROR: option -d given more than once"
ERR_MISSING_DECIMALS = "ERROR: missing decimals value"
ERR_INVALID_DECIMALS = "ERROR: invalid decimals value"
ERR_WRONG_ARGUMENTS = "ERROR: wrong number of arguments"
ERR_INVALID_VALUE = "ERROR: invalid value"
ERR_UNKNOWN_UNIT = "ERROR: unknown unit {}"
ERR_INCOMPATIBLE_UNITS = "ERROR: incompatible units"
ERR_OUT_OF_RANGE = "ERROR: value out of range"
ERR_BELOW_ABSOLUTE_ZERO = "ERROR: below absolute zero"
ERR_MISSING_FILE = "ERROR: missing file name"
ERR_CANNOT_OPEN = "ERROR: cannot open file {}"
ERR_INVALID_SPACING = "ERROR: invalid spacing"
ERR_UNKNOWN_COMMAND = "ERROR: unknown command {}"
ERR_MISSING_SUBCOMMAND = "ERROR: missing sub-command"
ERR_UNKNOWN_SUBCOMMAND = "ERROR: unknown sub-command {}"
ERR_INVALID_UNIT_NAME = "ERROR: invalid unit name {}"
ERR_BUILTIN_UNIT = "ERROR: cannot change built-in unit {}"
ERR_UNIT_EXISTS = "ERROR: unit {} already exists"
ERR_UNKNOWN_CATEGORY = "ERROR: unknown category {}"
ERR_TEMPERATURE_UNIT = "ERROR: cannot add temperature units"
ERR_INVALID_SIZE = "ERROR: invalid size"
ERR_TOO_MANY_UNITS = "ERROR: too many custom units"
ERR_INVALID_HISTORY_ID = "ERROR: invalid history id"
ERR_NO_HISTORY_ENTRY = "ERROR: no history entry {}"

MSG_UNIT_ADDED = "OK: unit {} added"
MSG_UNIT_UPDATED = "OK: unit {} updated"
MSG_UNIT_DELETED = "OK: unit {} deleted"
MSG_HISTORY_DELETED = "OK: history entry {} deleted"
MSG_HISTORY_CLEARED = "OK: history cleared"
MSG_HISTORY_EMPTY = "history is empty"

CONVERSION_LINE = "{} {} = {} {}"
LINE_ERROR = "line {}: {}"
HISTORY_LINE = "{}: {}"
SHOW_SIZED_LINE = "{}: {}, {} {}, {}"
SHOW_TEMPERATURE_LINE = "{}: {}, {}"
ORIGIN_BUILTIN = "built-in"
ORIGIN_CUSTOM = "custom"

# -------------------------------------------------------------------- errors


class UnitconvError(Exception):
    """An error of the specification; its text is the exact message to print."""


# ------------------------------------------------------- parsing/validation


def is_option(word: str) -> bool:
    """Return True if word is read as an option: '-' not followed by a digit or a dot (C1)."""
    return word.startswith("-") and re.match(VALUE_START_PATTERN, word) is None


def parse_options(words: list[str]) -> tuple[int | None, list[str]]:
    """Read the leading options and check errors 2-5 (C1, C2, C5, C13).

    Returns N (None when -d is not given) and the positional words.
    """
    unknown = None
    d_count = 0
    n_text = None
    index = 0
    while index < len(words) and is_option(words[index]):
        word = words[index]
        if word == "-d":
            d_count += 1
            if index + 1 < len(words):
                n_text = words[index + 1]
            index += 2
        else:
            if unknown is None:
                unknown = word
            index += 1
    positionals = words[index:]
    if unknown is not None:
        raise UnitconvError(ERR_UNKNOWN_OPTION.format(unknown))
    if d_count > 1:
        raise UnitconvError(ERR_REPEATED_DECIMALS)
    if d_count == 0:
        return None, positionals
    if n_text is None:
        raise UnitconvError(ERR_MISSING_DECIMALS)
    if re.fullmatch(DECIMALS_PATTERN, n_text) is None:
        raise UnitconvError(ERR_INVALID_DECIMALS)
    return int(n_text), positionals


def require_count(words: list[str], count: int) -> None:
    """Raise 'wrong number of arguments' (errors 6, 20) unless words has count items."""
    if len(words) != count:
        raise UnitconvError(ERR_WRONG_ARGUMENTS)


def parse_conversion(words: list[str]) -> tuple[str, str, str, int]:
    """Read [-d N] VALUE FROM TO (errors 2-6) and return VALUE, FROM, TO and N."""
    decimals, positionals = parse_options(words)
    require_count(positionals, 3)
    if decimals is None:
        decimals = DEFAULT_DECIMALS
    value_text, from_name, to_name = positionals
    return value_text, from_name, to_name, decimals


def find_unit(name: str, custom: dict[str, Unit]) -> Unit | None:
    """Return the built-in or custom unit called name, or None if it does not exist."""
    if name in BUILTIN_UNITS:
        return BUILTIN_UNITS[name]
    return custom.get(name)


def require_unit(name: str, custom: dict[str, Unit]) -> Unit:
    """Return the unit called name, or raise 'unknown unit' (errors 8, 9, 22)."""
    unit = find_unit(name, custom)
    if unit is None:
        raise UnitconvError(ERR_UNKNOWN_UNIT.format(name))
    return unit


def check_range(value_text: str, from_name: str, category: str) -> None:
    """Check VALUE against the range of its category and absolute zero (errors 11, 12)."""
    value = Decimal(value_text)
    if not MIN_VALUE[category] <= value <= MAX_VALUE:
        raise UnitconvError(ERR_OUT_OF_RANGE)
    if category == TEMPERATURE and value < ABSOLUTE_ZERO[from_name]:
        raise UnitconvError(ERR_BELOW_ABSOLUTE_ZERO)


def check_size(size_text: str) -> None:
    """Check the format and range of a custom unit SIZE (error 27, C6)."""
    if re.fullmatch(SIZE_PATTERN, size_text) is None or not 0 < Decimal(size_text) <= MAX_SIZE:
        raise UnitconvError(ERR_INVALID_SIZE)


# ---------------------------------------------------------------- conversion


def to_celsius(value: float, unit_name: str) -> float:
    """Convert a temperature in unit_name to degrees Celsius."""
    if unit_name == "C":
        celsius = value
    elif unit_name == "F":
        celsius = (value - 32) * 5 / 9
    else:
        celsius = value - 273.15
    return celsius


def from_celsius(celsius: float, unit_name: str) -> float:
    """Convert a temperature in degrees Celsius to unit_name."""
    if unit_name == "C":
        result = celsius
    elif unit_name == "F":
        result = celsius * 9 / 5 + 32
    else:
        result = celsius + 273.15
    return result


def compute_result(
    value: float, from_name: str, to_name: str, from_unit: Unit, to_unit: Unit
) -> float:
    """Apply the conversion formulas of the specification in double precision."""
    if from_name == to_name:
        result = value
    elif from_unit.category == TEMPERATURE:
        result = from_celsius(to_celsius(value, from_name), to_name)
    else:
        result = value * float(from_unit.size) / float(to_unit.size)
    return result


def convert_value(
    value_text: str, from_name: str, to_name: str, decimals: int, custom: dict[str, Unit]
) -> str:
    """Check errors 7-12, convert VALUE and return the line 'VALUE FROM = RESULT TO'."""
    if re.fullmatch(VALUE_PATTERN, value_text) is None:
        raise UnitconvError(ERR_INVALID_VALUE)
    from_unit = require_unit(from_name, custom)
    to_unit = require_unit(to_name, custom)
    if from_unit.category != to_unit.category:
        raise UnitconvError(ERR_INCOMPATIBLE_UNITS)
    check_range(value_text, from_name, from_unit.category)
    result = compute_result(float(value_text), from_name, to_name, from_unit, to_unit)
    return CONVERSION_LINE.format(value_text, from_name, format_result(result, decimals), to_name)


# ------------------------------------------------------ rounding/formatting


def format_result(result: float, decimals: int) -> str:
    """Round the exact binary value half away from zero to N decimals (C3) and format it."""
    with localcontext() as context:
        context.prec = ROUNDING_PRECISION
        rounded = Decimal(result).quantize(Decimal(1).scaleb(-decimals), rounding=ROUND_HALF_UP)
    if rounded.is_zero():
        rounded = rounded.copy_abs()
    return format(rounded, "f")


def list_lines(custom: dict[str, Unit]) -> list[str]:
    """Return the unit list lines, with custom units appended in creation order."""
    lines = []
    for category, text in LIST_LINES:
        names = [name for name, unit in custom.items() if unit.category == category]
        lines.append(" ".join([text, *names]))
    return lines


# --------------------------------------------------------------- single mode


def run_single(argv: list[str]) -> int:
    """Run a single-mode conversion [-d N] VALUE FROM TO with the built-in units."""
    value_text, from_name, to_name, decimals = parse_conversion(argv)
    print(convert_value(value_text, from_name, to_name, decimals, {}))
    return 0


# ----------------------------------------------------------------- file mode


@dataclass
class FileState:
    """State of one file-mode run: custom units, history and the next history ID."""

    custom: dict[str, Unit] = field(default_factory=dict)
    history: dict[int, HistoryEntry] = field(default_factory=dict)
    next_id: int = 1


# unit commands


def unit_add(args: list[str], state: FileState) -> None:
    """unit add NAME CATEGORY SIZE: checks errors 20, 21, 24-28 in this order (C7)."""
    require_count(args, 3)
    name, category, size_text = args
    if re.fullmatch(UNIT_NAME_PATTERN, name) is None:
        raise UnitconvError(ERR_INVALID_UNIT_NAME.format(name))
    if find_unit(name, state.custom) is not None:
        raise UnitconvError(ERR_UNIT_EXISTS.format(name))
    if category not in CATEGORIES:
        raise UnitconvError(ERR_UNKNOWN_CATEGORY.format(category))
    if category == TEMPERATURE:
        raise UnitconvError(ERR_TEMPERATURE_UNIT)
    check_size(size_text)
    if len(state.custom) >= MAX_CUSTOM_UNITS:
        raise UnitconvError(ERR_TOO_MANY_UNITS)
    state.custom[name] = Unit(category, size_text)
    print(MSG_UNIT_ADDED.format(name))


def unit_show(args: list[str], state: FileState) -> None:
    """unit show NAME: prints the category, size and origin of a unit (C9)."""
    require_count(args, 1)
    name = args[0]
    unit = require_unit(name, state.custom)
    if name in BUILTIN_UNITS:
        origin = ORIGIN_BUILTIN
    else:
        origin = ORIGIN_CUSTOM
    if unit.size is None:
        print(SHOW_TEMPERATURE_LINE.format(name, unit.category, origin))
    else:
        base = BASE_UNIT[unit.category]
        print(SHOW_SIZED_LINE.format(name, unit.category, unit.size, base, origin))


def require_custom_unit(name: str, state: FileState) -> None:
    """Check that name is an existing custom unit (errors 22, 23)."""
    require_unit(name, state.custom)
    if name in BUILTIN_UNITS:
        raise UnitconvError(ERR_BUILTIN_UNIT.format(name))


def unit_update(args: list[str], state: FileState) -> None:
    """unit update NAME SIZE: changes the size and keeps the unit's position (C17)."""
    require_count(args, 2)
    name, size_text = args
    require_custom_unit(name, state)
    check_size(size_text)
    state.custom[name] = state.custom[name]._replace(size=size_text)
    print(MSG_UNIT_UPDATED.format(name))


def unit_delete(args: list[str], state: FileState) -> None:
    """unit delete NAME: deletes a custom unit."""
    require_count(args, 1)
    name = args[0]
    require_custom_unit(name, state)
    del state.custom[name]
    print(MSG_UNIT_DELETED.format(name))


UNIT_SUBCOMMANDS = {
    "add": unit_add,
    "show": unit_show,
    "update": unit_update,
    "delete": unit_delete,
}


def cmd_unit(args: list[str], state: FileState) -> None:
    """unit SUB-COMMAND ...: dispatches to a unit sub-command (errors 18, 19, C12)."""
    if not args:
        raise UnitconvError(ERR_MISSING_SUBCOMMAND)
    handler = UNIT_SUBCOMMANDS.get(args[0])
    if handler is None:
        raise UnitconvError(ERR_UNKNOWN_SUBCOMMAND.format(args[0]))
    handler(args[1:], state)


# history


def add_history(state: FileState, entry: HistoryEntry) -> None:
    """Append an entry with the next ID, removing the oldest one if the history is full."""
    if len(state.history) >= MAX_HISTORY:
        del state.history[next(iter(state.history))]
    state.history[state.next_id] = entry
    state.next_id += 1


def find_history_id(id_text: str, state: FileState) -> int:
    """Return the ID of an existing entry, checking errors 29 and 30 (C16)."""
    if re.fullmatch(HISTORY_ID_PATTERN, id_text) is None:
        raise UnitconvError(ERR_INVALID_HISTORY_ID)
    entry_id = int(id_text)
    if entry_id not in state.history:
        raise UnitconvError(ERR_NO_HISTORY_ENTRY.format(id_text))
    return entry_id


def print_history(state: FileState) -> None:
    """history: prints the entries oldest first as 'ID: TEXT', or 'history is empty'."""
    if state.history:
        lines = [HISTORY_LINE.format(key, entry.text) for key, entry in state.history.items()]
        print("\n".join(lines))
    else:
        print(MSG_HISTORY_EMPTY)


def history_delete(args: list[str], state: FileState) -> None:
    """history delete ID: deletes one entry."""
    require_count(args, 1)
    entry_id = find_history_id(args[0], state)
    del state.history[entry_id]
    print(MSG_HISTORY_DELETED.format(args[0]))


def history_redo(args: list[str], state: FileState) -> None:
    """history redo [-d N] ID: converts an entry again and adds a new entry (C5, C14, C15)."""
    decimals, positionals = parse_options(args)
    require_count(positionals, 1)
    entry = state.history[find_history_id(positionals[0], state)]
    if decimals is None:
        decimals = entry.decimals
    line = convert_value(entry.value, entry.from_name, entry.to_name, decimals, state.custom)
    print(line)
    add_history(state, HistoryEntry(line, entry.value, entry.from_name, entry.to_name, decimals))


def history_clear(args: list[str], state: FileState) -> None:
    """history clear: deletes all entries; IDs keep counting (C16)."""
    require_count(args, 0)
    state.history.clear()
    print(MSG_HISTORY_CLEARED)


HISTORY_SUBCOMMANDS = {"delete": history_delete, "redo": history_redo, "clear": history_clear}


def cmd_history(args: list[str], state: FileState) -> None:
    """history [SUB-COMMAND ...]: lists the history or dispatches to a sub-command (error 19)."""
    if not args:
        print_history(state)
        return
    handler = HISTORY_SUBCOMMANDS.get(args[0])
    if handler is None:
        raise UnitconvError(ERR_UNKNOWN_SUBCOMMAND.format(args[0]))
    handler(args[1:], state)


# other commands and dispatcher


def cmd_convert(args: list[str], state: FileState) -> None:
    """convert [-d N] VALUE FROM TO: converts with the current units and adds a history entry."""
    value_text, from_name, to_name, decimals = parse_conversion(args)
    line = convert_value(value_text, from_name, to_name, decimals, state.custom)
    print(line)
    add_history(state, HistoryEntry(line, value_text, from_name, to_name, decimals))


def cmd_list(args: list[str], state: FileState) -> None:
    """list: prints the unit list including the custom units."""
    require_count(args, 0)
    print("\n".join(list_lines(state.custom)))


def cmd_help(args: list[str], state: FileState) -> None:
    """help: prints 'Commands:' and the 11 command forms (C20)."""
    require_count(args, 0)
    print("\n".join(COMMAND_HELP_LINES))


COMMANDS = {
    "convert": cmd_convert,
    "unit": cmd_unit,
    "list": cmd_list,
    "history": cmd_history,
    "help": cmd_help,
}


def run_line(line: str, state: FileState) -> None:
    """Run one non-empty, non-comment line of a file (errors 16, 17)."""
    if line.startswith(" ") or line.endswith(" ") or "  " in line:
        raise UnitconvError(ERR_INVALID_SPACING)
    words = line.split(" ")
    handler = COMMANDS.get(words[0])
    if handler is None:
        raise UnitconvError(ERR_UNKNOWN_COMMAND.format(words[0]))
    handler(words[1:], state)


def run_file(path: str) -> int:
    """Run the commands in FILE line by line and return the exit code (error 15)."""
    try:
        with open(path, encoding="ascii", newline="") as file:
            content = file.read()
    except (OSError, UnicodeDecodeError):
        raise UnitconvError(ERR_CANNOT_OPEN.format(path)) from None
    state = FileState()
    exit_code = 0
    for number, line in enumerate(content.split("\n"), start=1):
        if line == "" or line.startswith("#"):
            continue
        try:
            run_line(line, state)
        except UnitconvError as error:
            print(LINE_ERROR.format(number, error))
            exit_code = 1
    return exit_code


def run_file_option(args: list[str]) -> int:
    """Handle the arguments after -f (errors 13, 14) and run the file."""
    if not args:
        raise UnitconvError(ERR_MISSING_FILE)
    if len(args) > 1:
        raise UnitconvError(ERR_WRONG_ARGUMENTS)
    return run_file(args[0])


# ---------------------------------------------------------------------- main


def run_program(argv: list[str]) -> int:
    """Choose the mode from the first argument (error 1, -h, -l, -f, single mode)."""
    if not argv:
        raise UnitconvError(USAGE_LINE)
    if argv[0] == "-h":
        print("\n".join(HELP_LINES))
        return 0
    if argv[0] == "-l":
        print("\n".join(list_lines({})))
        return 0
    if argv[0] == "-f":
        return run_file_option(argv[1:])
    return run_single(argv)


def main(argv: list[str]) -> int:
    """Run unitconv with argv (no program name), print to stdout and return the exit code."""
    try:
        return run_program(argv)
    except UnitconvError as error:
        print(error)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
