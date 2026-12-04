"""Pure calculator logic, independent of Flet so it can be unit-tested."""

import math
from decimal import Decimal, InvalidOperation

MAX_DIGITS = 12

# Display symbols mapped to Python operators.
SYMBOL_TO_OP = {"+": "+", "−": "-", "×": "*", "÷": "/", "^": "**"}
OP_TO_SYMBOL = {op: symbol for symbol, op in SYMBOL_TO_OP.items()}


def format_number(value: Decimal) -> str:
    """Render a Decimal without scientific notation or trailing zeros."""
    if value == value.to_integral_value():
        return str(int(value))
    return format(value.normalize(), "f")


def calculate(left: Decimal, operator: str, right: Decimal) -> Decimal:
    """Apply an internal operator ("+", "-", "*", "/")."""
    if operator == "+":
        return left + right
    if operator == "-":
        return left - right
    if operator == "*":
        return left * right
    if operator == "/":
        if right == 0:
            raise ZeroDivisionError("division by zero")
        return left / right
    if operator == "**":
        try:
            return left ** right
        except (InvalidOperation, OverflowError, ValueError) as exc:
            raise ArithmeticError(str(exc)) from exc
    raise ValueError(f"unknown operator: {operator!r}")


def _clean_float(value: float) -> str:
    """Render a float result compactly (10 significant digits)."""
    if not math.isfinite(value):
        raise ValueError("non-finite result")
    return f"{value:.10g}"


def _factorial(value: Decimal) -> Decimal:
    if value != value.to_integral_value() or value < 0 or value > 1000:
        raise ValueError("factorial domain")
    return Decimal(math.factorial(int(value)))


def _digits(entry: str) -> int:
    return sum(char.isdigit() for char in entry)


class Calculator:
    """An immediate-execution calculator state machine.

    `entry` is the number being typed, `accumulator` holds the running total,
    and `operator` is the pending display symbol ("+", "−", "×", "÷").
    """

    def __init__(self) -> None:
        self.entry = "0"
        self.accumulator: Decimal | None = None
        self.operator: str | None = None
        self.overwrite = True
        self.has_operand = False
        self.expression = ""
        self.error = False
        self.angle_degrees = True
        self.memory: Decimal | None = None

    @property
    def has_memory(self) -> bool:
        return self.memory is not None

    @property
    def display(self) -> str:
        return self.entry

    def clear(self) -> None:
        self.entry = "0"
        self.accumulator = None
        self.operator = None
        self.overwrite = True
        self.has_operand = False
        self.expression = ""
        self.error = False

    def backspace(self) -> None:
        if self.error or self.overwrite:
            return
        self.entry = self.entry[:-1] or "0"

    def toggle_sign(self) -> None:
        if self.error or self.entry == "0":
            return
        self.entry = self.entry[1:] if self.entry.startswith("-") else "-" + self.entry

    def percent(self) -> None:
        if self.error:
            return
        self.entry = format_number(Decimal(self.entry) / 100)

    def digit(self, digit: str) -> None:
        assert len(digit) == 1 and digit.isdigit()
        if self.error:
            self.clear()
        if self.overwrite or self.entry == "0":
            self.entry = digit
            self.overwrite = False
        elif self.entry == "-0":
            self.entry = "-" + digit
        elif _digits(self.entry) < MAX_DIGITS:
            self.entry += digit
        self.has_operand = True

    def dot(self) -> None:
        if self.error:
            self.clear()
        if self.overwrite:
            self.entry = "0."
            self.overwrite = False
        elif "." not in self.entry:
            self.entry += "."
        self.has_operand = True

    def press_operator(self, symbol: str) -> None:
        if self.error:
            return
        value = Decimal(self.entry)
        if self.operator is not None and self.accumulator is not None and self.has_operand:
            try:
                self.accumulator = calculate(
                    self.accumulator, SYMBOL_TO_OP[self.operator], value
                )
            except (ArithmeticError, ValueError):
                self._fail()
                return
            self.entry = format_number(self.accumulator)
        else:
            self.accumulator = value
        self.operator = symbol
        self.overwrite = True
        self.has_operand = False
        self.expression = f"{self.entry} {symbol}"

    def equals(self) -> None:
        if self.error or self.operator is None or self.accumulator is None:
            return
        right = Decimal(self.entry)
        left = self.accumulator
        symbol = self.operator
        try:
            result = calculate(left, SYMBOL_TO_OP[symbol], right)
        except (ArithmeticError, ValueError):
            self._fail()
            return
        self.expression = (
            f"{format_number(left)} {symbol} {format_number(right)} ="
        )
        self.entry = format_number(result)
        self.accumulator = None
        self.operator = None
        self.overwrite = True
        self.has_operand = False

    def toggle_angle(self) -> None:
        self.angle_degrees = not self.angle_degrees

    @property
    def angle_label(self) -> str:
        return "DEG" if self.angle_degrees else "RAD"

    def apply_function(self, name: str) -> None:
        """Apply a scientific function or insert a constant to the entry."""
        if self.error:
            return
        if name in ("π", "e"):
            value = Decimal(str(math.pi)) if name == "π" else Decimal(str(math.e))
            self.entry = str(value)[:12]
            self.expression = name
            self.overwrite = True
            self.has_operand = True
            return

        before = format_number(Decimal(self.entry))
        try:
            value = Decimal(self.entry)
            if name in ("sin", "cos", "tan"):
                angle = float(value)
                if self.angle_degrees:
                    angle = math.radians(angle)
                result_text = _clean_float(getattr(math, name)(angle))
            elif name == "ln":
                if value <= 0:
                    raise ValueError("domain")
                result_text = _clean_float(math.log(float(value)))
            elif name == "log":
                if value <= 0:
                    raise ValueError("domain")
                result_text = _clean_float(math.log10(float(value)))
            elif name == "√":
                if value < 0:
                    raise ValueError("domain")
                result_text = _clean_float(math.sqrt(float(value)))
            elif name == "x²":
                result_text = format_number(value * value)
            elif name == "n!":
                result_text = format_number(_factorial(value))
            else:
                raise ValueError(f"unknown function: {name!r}")
        except (ArithmeticError, ValueError, OverflowError):
            self._fail()
            return

        self.expression = f"{before}!" if name == "n!" else f"{name}({before})"
        self.entry = result_text
        self.overwrite = True
        self.has_operand = True

    def memory_clear(self) -> None:
        """MC: forget the stored value. Works even in the error state."""
        self.memory = None
        if not self.error:
            self.expression = "MC"

    def memory_add(self) -> None:
        """M+: add the current entry to memory (脳に刻む)."""
        if self.error:
            return
        base = self.memory if self.memory is not None else Decimal(0)
        self.memory = base + Decimal(self.entry)
        self.expression = f"M = {format_number(self.memory)}"
        self.overwrite = True
        self.has_operand = True

    def memory_subtract(self) -> None:
        """M-: subtract the current entry from memory."""
        if self.error:
            return
        base = self.memory if self.memory is not None else Decimal(0)
        self.memory = base - Decimal(self.entry)
        self.expression = f"M = {format_number(self.memory)}"
        self.overwrite = True
        self.has_operand = True

    def memory_recall(self) -> None:
        """MR: bring the stored value back into the entry."""
        if self.error or self.memory is None:
            return
        self.entry = format_number(self.memory)
        self.expression = "MR"
        self.overwrite = True
        self.has_operand = True

    def _fail(self) -> None:
        self.entry = "Error"
        self.accumulator = None
        self.operator = None
        self.overwrite = True
        self.has_operand = False
        self.expression = ""
        self.error = True
