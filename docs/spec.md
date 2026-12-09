# Specification for program unitconv

Software Verification and Validation, group assignment: Program Specification

Paltin Flavius, David Ilasi, Samuel Smarandache (Group 19, v2)  
*Annotated with the clarifications adopted by Group 05*


**How to read this document.** All text outside the quoted blocks (`>`) is Group 19's original specification (v2), unchanged. Each quoted block, labelled **Clarification Cn (Group 05)**, resolves an ambiguity in the text just above it without adding, removing or changing any behaviour the original states. The last section lists all 20 clarifications together. Expected outputs of test cases are derived only from this document.


## Name

unitconv: converts values between units of length, mass and temperature, manages custom units and keeps a history of conversions.

## Usage

    unitconv [-d N] VALUE FROM TO
    unitconv -f FILE
    unitconv -l
    unitconv -h

## Description

In single mode unitconv takes a value, a source unit (FROM) and a target unit (TO) from the same category, and prints the converted value. In file mode (`-f`) it runs the commands in FILE, one per line (see File mode). Unit names are case-sensitive.

| Category    | Units                 | Size of the unit                                 |
|-------------|-----------------------|--------------------------------------------------|
| Length      | mm, cm, m, km, in, ft | 0.001 m, 0.01 m, 1 m, 1000 m, 0.0254 m, 0.3048 m |
| Mass        | g, kg, lb             | 0.001 kg, 1 kg, 0.45359237 kg                    |
| Temperature | C, F, K               | degree Celsius, degree Fahrenheit, kelvin        |

Length and mass (built-in or custom units) use result = VALUE \* (size of FROM) / (size of TO). Temperature uses F = C \* 9 / 5 + 32 and K = C + 273.15 and their inverses (F to K and K to F go through C). For the same unit, the result is VALUE.

## Output

- The result is rounded to N decimals, half away from zero. N is 2 unless option `-d` is used. With N = 0 there is no decimal point. A result that rounds to zero has no minus sign (0.00, never -0.00). There is no exponent and no thousands separator (for example 1000000000.00).
- A successful conversion prints one line, `VALUE FROM = RESULT TO`. VALUE is copied exactly as the user typed it.
- Everything is printed to the standard output. In file mode every error line starts with `line L:`, where L is the line number in FILE (empty and comment lines are counted).
- The exit code is 0 after a conversion, `-h`, `-l`, or a file in which no line gave an error. It is 1 in every other case.


> **Clarification C3 (Group 05) – rounding.** The double-precision result is rounded half away from zero using its exact binary value. A half that is exactly representable in binary must round away from zero: `-d 0 -17.5 C F` → `-17.5 C = 1 F`, `-d 0 2.5 m m` → `2.5 m = 3 m`, `-d 1 0.25 m m` → `0.25 m = 0.3 m`. Only decimal halves that cannot be represented exactly (e.g. 1.005) fall under the first Limitation.



> **Clarification C4 (Group 05) – error prefix in file mode.** In file mode every error line is prefixed `line L: `, including errors 2–12 raised by `convert` and `history redo` (F1 `convert 1 m kg` → `line 1: ERROR: incompatible units`). `convert` with no further words gives error 6 (`line L: ERROR: wrong number of arguments`).


## Examples


    $ unitconv 100 C F
    100 C = 212.00 F
    $ unitconv -d 0 1.5 km m
    1.5 km = 1500 m
    $ unitconv 10 kg lb
    10 kg = 22.05 lb

    $ unitconv -d 4 1 lb kg
    1 lb = 0.4536 kg
    $ unitconv 98.6 F C
    98.6 F = 37.00 C
    $ unitconv 0 K C
    0 K = -273.15 C


`unitconv -f units.txt` (exit code 1, because line 5 gives an error):

| Line in units.txt              | Output                                                                                                       |
|--------------------------------|--------------------------------------------------------------------------------------------------------------|
| unit add stone mass 6.35029318 | `OK: unit stone added`                                                                  |
| convert 2 stone kg             | `2 stone = 12.70 kg`                                                                    |
| unit update stone 6.35         | `OK: unit stone updated`                                                                |
| history redo -d 4 1            | `2 stone = 12.7000 kg` (uses the new size)                                              |
| unit delete km                 | `line 5: ERROR: cannot change built-in unit km`                                         |
| history                        | `1: 2 stone = 12.70 kg` and `2: 2 stone = 12.7000 kg` on two lines |

## Options

All options come before VALUE. An argument that starts with `-` followed by a digit or a dot is a VALUE (for example `-40`). Any other argument that starts with `-` before VALUE is an unknown option.

| Option  | Effect                                                                                                                                               |
|---------|------------------------------------------------------------------------------------------------------------------------------------------------------|
| -h      | Prints the help text below and stops. Only recognized as the first argument; the other arguments are not checked. Elsewhere it is an unknown option. |
| -l      | Prints the list of units below and stops. Same position rule as `-h`.                                                                                |
| -d N    | Number of decimals of the result: an integer from 0 to 4, without sign or leading zeros. At most once.                                               |
| -f FILE | Runs the commands in FILE. Only recognized as the first argument, and exactly one argument must follow it. Elsewhere it is an unknown option.        |


> **Clarification C1 (Group 05) – option scanning and error order.** Leading arguments are read as options until the first argument that does not start with `-`, or that starts with `-` followed by a digit or a dot. Arguments after that point are never options. Errors 2–6 are then checked in table order over all the options read. Error 2 names the first unknown option, and `-` and `--` are unknown options. Examples: `-d 9 -d 2 1 m cm` → `ERROR: option -d given more than once`; `-d 9 -x 1 m cm` → `ERROR: unknown option -x`; `1 m cm -d 2` → `ERROR: wrong number of arguments`; `1 -m cm` → `ERROR: unknown unit -m`.



> **Clarification C2 (Group 05) – argument of -d.** The argument after `-d` is always taken as N, whatever it starts with: `-d -1 5 m cm` and `-d -d 1 m cm` → `ERROR: invalid decimals value`.


Help text printed by `-h` (left) and list printed by `-l` (right):


    Usage: unitconv [-d N] VALUE FROM TO
           unitconv -f FILE
           unitconv -l
           unitconv -h
    Options:
      -h       show this help
      -l       list the available units
      -d N     number of decimals of the result (0 to 4, default 2)
      -f FILE  run the commands in FILE

    Length: mm cm m km in ft
    Mass: g kg lb
    Temperature: C F K



> **Clarification C8 (Group 05) – exact help text.** `-h` prints exactly the 9 lines in the box above. Lines 2–4 are indented by 7 spaces, option lines by 2 spaces, and each description starts at column 12. There are no trailing spaces.


## File mode

Each line holds one command, with words separated by exactly one space and no space at the start or end. Empty lines and lines starting with `#` are skipped. Commands are lowercase. Lines run in order; a line with an error prints one error line, changes nothing, and the next line still runs. Custom units and the history start empty and are not saved after the run.


> **Clarification C11 (Group 05) – empty and comment lines.** Only a line with zero characters is empty. A line whose first character is `#` is skipped before the spacing check (`# note` is skipped). A line made only of spaces is not empty and gives error 16 (`line L: ERROR: invalid spacing`).


| Command                        | Effect                                                                                                                                                                         |
|--------------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| convert \[-d N\] VALUE FROM TO | Converts like single mode and adds the line to the history.                                                                                                                    |
| unit add NAME CATEGORY SIZE    | Creates a custom unit. Prints `OK: unit NAME added`.                                                                                                      |
| unit show NAME                 | Prints e.g. `stone: mass, 6.35029318 kg, custom`, `km: length, 1000 m, built-in` or `C: temperature, built-in`. |
| unit update NAME SIZE          | Changes the size of a custom unit. Prints `OK: unit NAME updated`.                                                                                        |
| unit delete NAME               | Deletes a custom unit. Prints `OK: unit NAME deleted`.                                                                                                    |
| list                           | Like `-l`, with custom units added at the end of their category line in creation order.                                                                                        |
| history                        | Prints the entries oldest first as `ID: TEXT`, or `history is empty`.                                                                |
| history delete ID              | Deletes one entry. Prints `OK: history entry ID deleted`.                                                                                                 |
| history redo \[-d N\] ID       | Converts the entry’s VALUE, FROM and TO again with the current units, and with its N unless `-d` is given. Adds a new entry.                                                   |
| history clear                  | Deletes all entries. Prints `OK: history cleared`.                                                                                                        |
| help                           | Prints `Commands:` and then the 11 command forms of this table, one per line, indented by two spaces.                                                     |


> **Clarification C9 (Group 05) – unit show.** Built-in sizes are printed exactly as in the unit table (0.001, 0.01, 1, 1000, 0.0254, 0.3048 m; 0.001, 1, 0.45359237 kg), e.g. `in: length, 0.0254 m, built-in`, `lb: mass, 0.45359237 kg, built-in`. A custom unit shows the SIZE most recently typed in `unit add` or `unit update` (after `unit update stone 6.35`: `stone: mass, 6.35 kg, custom`).



> **Clarification C13 (Group 05) – options inside convert.** Inside `convert`, `-d` is the only option. `-h`, `-l` and `-f` are unknown options: `convert -h 1 m cm` → `line L: ERROR: unknown option -h`.



> **Clarification C17 (Group 05) – creation order in list.** Creation order is the order of the `unit add` that created each existing unit. `unit update` does not move a unit; a unit that is deleted and added again goes to the end of its line. Example: add foo, add bar (length), update foo → `Length: mm cm m km in ft foo bar`; then delete foo, add foo → `Length: mm cm m km in ft bar foo`.



> **Clarification C20 (Group 05) – help command.** `help` prints `Commands:` followed by these 11 lines, each preceded by two spaces: `convert [-d N] VALUE FROM TO`, `unit add NAME CATEGORY SIZE`, `unit show NAME`, `unit update NAME SIZE`, `unit delete NAME`, `list`, `history`, `history delete ID`, `history redo [-d N] ID`, `history clear`, `help`.


**Custom units.** Only length or mass. SIZE is the size in metres or kilograms. At most 10 can exist at once; deleting one frees a place. They use the value ranges of their category. Built-in units cannot be updated or deleted, and the category of a unit never changes. `unit show` copies SIZE as the user typed it.

**History.** Every successful `convert` and `history redo` adds one entry with the printed line (TEXT), VALUE, FROM, TO and N. IDs start at 1 and are never reused. The history holds at most 20 entries; when it is full, the oldest entry is removed before a new one is added.


> **Clarification C14 (Group 05) – N of a redo.** Without `-d`, `history redo` uses the N stored in the entry. The new entry stores the N actually used. (F: `convert -d 4 1 lb kg`, `history redo 1`, `history redo 2` → `1 lb = 0.4536 kg` three times.)



> **Clarification C15 (Group 05) – redo when the history is full.** The entry to redo is looked up before the oldest entry is removed. With entries 1–20, `history redo 1` succeeds and adds entry 21, and entry 1 is then removed (`history` shows entries 2–21).



> **Clarification C16 (Group 05) – IDs.** IDs keep counting after deletions and after `history clear` (F: `convert 1 m cm`, `history clear`, `convert 1 m cm`, `history` → last line `2: 1 m = 100.00 cm`). `0` has a valid ID format, so it gives error 30 (`line L: ERROR: no history entry 0`).


## Input Data

**VALUE:** an optional minus sign, an integer part of one to seven digits without leading zeros (0 is valid, 007 is not), and optionally a dot followed by one or two digits. No exponent, plus sign, decimal comma or spaces. -0 and 0 are the same value. Allowed range: 0 to 1000000.00 for length and mass; -1000000.00 to 1000000.00 for temperature, and not below absolute zero (-273.15 C, -459.67 F, 0 K; absolute zero itself is valid).


> **Clarification C10 (Group 05) – range and absolute zero.** Errors 11 and 12 check VALUE only, in the FROM unit, against the limits above. The result has no range limit (`1000000 km m` → `1000000 km = 1000000000.00 m`). `-0` is valid in every category and is printed as typed (`-0 m cm` → `-0 m = 0.00 cm`). `-0.01 K C` → `ERROR: below absolute zero`.


**FROM, TO:** built-in units, or custom units that exist at that moment, of the same category. **NAME** (new unit): one to eight lowercase letters a–z, not the name of an existing unit. **CATEGORY:** length or mass. **SIZE:** like VALUE without sign, with one to eight decimals; greater than 0 and at most 1000000. **ID:** an integer of one to six digits, without sign or leading zeros.


> **Clarification C6 (Group 05) – SIZE format.** As in VALUE, the decimal part of SIZE is optional. When present it has one to eight digits. The integer part follows the VALUE rule (one to seven digits, no leading zeros). `unit add foo length 2` → `OK: unit foo added`.


## Errors

The program prints one line and does nothing else. Checks are done in table order and only the first error is reported. Words in \<\> stand for the text the user typed.

| No.  | Situation                                                     | Message                                     |
|------|---------------------------------------------------------------|---------------------------------------------|
| 1    | No arguments                                                  | Usage: unitconv \[-d N\] VALUE FROM TO      |
| 2    | Unknown option                                                | ERROR: unknown option \<ARG\>               |
| 3    | Option -d appears twice                                       | ERROR: option -d given more than once       |
| 4    | Option -d is the last argument                                | ERROR: missing decimals value               |
| 5    | The argument after -d is not an integer from 0 to 4           | ERROR: invalid decimals value               |
| 6    | Not three arguments after the options                         | ERROR: wrong number of arguments            |
| 7    | VALUE has an incorrect format                                 | ERROR: invalid value                        |
| 8, 9 | FROM / TO is not a known unit                                 | ERROR: unknown unit \<FROM\> / \<TO\>       |
| 10   | FROM and TO belong to different categories                    | ERROR: incompatible units                   |
| 11   | VALUE is outside the range of its category                    | ERROR: value out of range                   |
| 12   | A temperature is below absolute zero                          | ERROR: below absolute zero                  |
| 13   | -f is the last argument                                       | ERROR: missing file name                    |
| 14   | -f is followed by more than one argument                      | ERROR: wrong number of arguments            |
| 15   | FILE cannot be opened                                         | ERROR: cannot open file \<FILE\>            |
| 16   | Space at the start or end of the line, or two spaces in a row | ERROR: invalid spacing                      |
| 17   | The first word is not a command                               | ERROR: unknown command \<WORD\>             |
| 18   | unit or history without a needed sub-command                  | ERROR: missing sub-command                  |
| 19   | Unknown sub-command                                           | ERROR: unknown sub-command \<WORD\>         |
| 20   | Wrong number of arguments for the command                     | ERROR: wrong number of arguments            |
| 21   | NAME in unit add has an incorrect format                      | ERROR: invalid unit name \<NAME\>           |
| 22   | NAME in unit show/update/delete is not a known unit           | ERROR: unknown unit \<NAME\>                |
| 23   | NAME in unit update/delete is a built-in unit                 | ERROR: cannot change built-in unit \<NAME\> |
| 24   | NAME in unit add already exists                               | ERROR: unit \<NAME\> already exists         |
| 25   | CATEGORY is not length, mass or temperature                   | ERROR: unknown category \<CATEGORY\>        |
| 26   | CATEGORY is temperature                                       | ERROR: cannot add temperature units         |
| 27   | SIZE has an incorrect format or is out of range               | ERROR: invalid size                         |
| 28   | There are already 10 custom units                             | ERROR: too many custom units                |
| 29   | ID has an incorrect format                                    | ERROR: invalid history id                   |
| 30   | No history entry has this ID                                  | ERROR: no history entry \<ID\>              |

Errors 16 to 30 are printed after `line L:`. In a file, `convert` uses errors 2 to 12 on the words after `convert`, and `history redo` checks `-d` (2 to 5), then 20, 29 and 30, then 8 to 12 on the stored conversion with the current units.


> **Clarification C18 (Group 05) – error 1.** With no arguments, only the single line `Usage: unitconv [-d N] VALUE FROM TO` is printed (exit code 1), not the whole help text.



> **Clarification C19 (Group 05) – options with nothing after them.** `-d 2` with nothing after it has zero arguments after the options, so it gives error 6 (`ERROR: wrong number of arguments`), not error 1.



> **Clarification C12 (Group 05) – error 18.** Error 18 applies only to `unit` with no sub-command. `history` on its own is the command that lists the history.



> **Clarification C7 (Group 05) – check order in unit add.** `unit add` checks errors 20, 21, 24, 25, 26, 27 and 28 in this order. The format of NAME is checked before whether it exists: `unit add C length 1` → error 21, `unit add km length 1` → error 24, `unit add foo temperature x` → error 26, and `unit add zz length 0` with 10 custom units → error 27.



> **Clarification C5 (Group 05) – words of history redo.** The words after `redo` follow the single-mode option rule (C1). A word starting with `-` followed by a digit or a dot is taken as the ID: `history redo -1` → error 29. Any other word starting with `-` before the ID is an unknown option: `history redo -x 1` → error 2. Any word after the ID gives error 20: `history redo 1 -d 2` → error 20.


## Limitations

- Calculations use double precision. A result exactly halfway between two rounded values (for example x.xx5) may round the other way, and results above 1000000000000000 may lose precision.
- Arguments have at most 64 characters; a file has at most 1000 lines of at most 128 characters. Behaviour beyond these limits is not defined.
- Only ASCII and LF line endings (no CRLF) are supported, and the decimal separator is always the dot.

## Clarifications adopted by Group 05

These clarifications resolve ambiguities in Group 19's specification. They do not add, remove or change any behaviour the specification states. Together with the specification, they are the only source of expected outputs.

- **C1. Option scanning.** Leading arguments are read as options until the first argument that does not start with `-`, or that starts with `-` followed by a digit or a dot. Later arguments are never options. Errors 2–6 are checked in table order over all the options read. Error 2 names the first unknown option, and `-` and `--` are unknown options.
- **C2. Argument of -d.** The argument after `-d` is always taken as N, so `-d -1 5 m cm` and `-d -d 1 m cm` give error 5.
- **C3. Rounding.** The double result is rounded half away from zero on its exact binary value. Exactly representable halves round away from zero (`-d 0 -17.5 C F` → 1), and only non-representable decimal halves (e.g. 1.005) fall under the Limitation.
- **C4. Error prefix.** In file mode every error line, including errors 2–12 of `convert` and `history redo`, starts with `line L: `. `convert` without further words gives error 6.
- **C5. history redo words.** The words after `redo` follow clarification 1. A word starting with `-` followed by a digit or a dot is the ID (error 29), any other word starting with `-` before the ID is an unknown option (error 2), and a word after the ID gives error 20.
- **C6. SIZE format.** The decimal part is optional and, when present, has one to eight digits. The integer part follows the VALUE rule.
- **C7. unit add check order.** Errors are checked in the order 20, 21, 24, 25, 26, 27, 28, so a NAME with an invalid format (e.g. `C`) gives error 21 even if a unit with that name exists.
- **C8. Help text.** `-h` prints exactly the 9 lines of the specification's help box: 7-space indentation for lines 2–4, 2 spaces before each option, descriptions starting at column 12, and no trailing spaces.
- **C9. unit show.** Built-in sizes are printed as written in the unit table (e.g. `in: length, 0.0254 m, built-in`). A custom unit shows the SIZE most recently typed in `unit add` or `unit update`.
- **C10. Range and absolute zero.** Errors 11 and 12 check VALUE only, in its FROM unit, and the result has no range limit. `-0` is valid in every category and is printed as typed.
- **C11. Empty and comment lines.** Only a zero-length line is empty. A line whose first character is `#` is skipped before the spacing check, and a line of only spaces gives error 16.
- **C12. Error 18.** It applies only to `unit` without a sub-command. `history` alone lists the history.
- **C13. Options inside convert.** Only `-d` is an option. `-h`, `-l` and `-f` give error 2.
- **C14. N of a redo.** Without `-d`, a redo uses the entry's stored N. The new entry stores the N actually used.
- **C15. Redo with a full history.** The entry is looked up before the oldest entry is removed, so redoing the oldest entry of a full history succeeds.
- **C16. IDs.** IDs keep counting after deletions and after `history clear`. `0` has a valid format and gives error 30.
- **C17. Creation order in list.** `unit update` does not change a unit's position. A deleted and re-added unit goes to the end of its category line.
- **C18. Error 1.** Only the line `Usage: unitconv [-d N] VALUE FROM TO` is printed.
- **C19. Options only.** `-d 2` with nothing after it gives error 6.
- **C20. help command.** Prints `Commands:` and then the 11 command forms exactly as written in the command table, each preceded by two spaces.
