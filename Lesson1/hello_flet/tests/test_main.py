"""Unit tests for the calculator logic and UI wiring."""

import main
from calculator import Calculator, calculate, format_number


def feed(calc: Calculator, *keys: str) -> None:
    """Simulate button presses through the same mapping the UI uses."""
    for key in keys:
        if key == "C":
            calc.clear()
        elif key == "⌫":
            calc.backspace()
        elif key == "±":
            calc.toggle_sign()
        elif key == "%":
            calc.percent()
        elif key == "=":
            calc.equals()
        elif key == "DEG":
            calc.toggle_angle()
        elif key == "MC":
            calc.memory_clear()
        elif key == "MR":
            calc.memory_recall()
        elif key == "M+":
            calc.memory_add()
        elif key == "M−":
            calc.memory_subtract()
        elif key in ("÷", "×", "−", "+", "^"):
            calc.press_operator(key)
        elif key in ("sin", "cos", "tan", "ln", "log", "√", "x²", "n!", "π", "e"):
            calc.apply_function(key)
        elif key == ".":
            calc.dot()
        else:
            calc.digit(key)


def test_addition():
    calc = Calculator()
    feed(calc, "1", "2", "+", "5", "=")
    assert calc.display == "17"
    assert calc.expression == "12 + 5 ="


def test_chained_operators_are_immediate_execution():
    calc = Calculator()
    feed(calc, "2", "×", "3", "+", "4", "=")
    assert calc.display == "10"
    assert calc.expression == "6 + 4 ="


def test_decimal_precision_has_no_float_error():
    calc = Calculator()
    feed(calc, "0", ".", "1", "+", "0", ".", "2", "=")
    assert calc.display == "0.3"


def test_division_by_zero_shows_error_then_clear_recovers():
    calc = Calculator()
    feed(calc, "8", "÷", "0", "=")
    assert calc.display == "Error"
    calc.clear()
    assert calc.display == "0"
    assert calc.expression == ""


def test_percent_and_sign_toggle():
    calc = Calculator()
    feed(calc, "5", "0", "%")
    assert calc.display == "0.5"
    feed(calc, "±")
    assert calc.display == "-0.5"
    feed(calc, "±")
    assert calc.display == "0.5"


def test_dot_can_only_be_added_once_per_entry():
    calc = Calculator()
    feed(calc, "1", ".", "2", ".", "3")
    assert calc.display == "1.23"


def test_backspace_edits_current_entry_only():
    calc = Calculator()
    feed(calc, "1", "2", "3", "⌫")
    assert calc.display == "12"
    feed(calc, "+", "⌫")  # overwrite mode: ignored
    assert calc.entry == "12"
    assert calc.operator == "+"


def test_digit_limit_is_enforced():
    calc = Calculator()
    feed(calc, *(["9"] * 20))
    assert len(calc.entry) == 12


def test_operator_can_be_replaced_before_entering_a_number():
    calc = Calculator()
    feed(calc, "2", "×", "+", "3", "=")
    assert calc.display == "5"


def test_scientific_functions_degrees():
    calc = Calculator()
    feed(calc, "3", "0", "sin")
    assert calc.display == "0.5"
    assert calc.expression == "sin(30)"

    feed(calc, "C", "6", "0", "cos")
    assert calc.display == "0.5"

    feed(calc, "C", "1", "6", "√")
    assert calc.display == "4"

    feed(calc, "C", "5", "x²")
    assert calc.display == "25"

    feed(calc, "C", "5", "n!")
    assert calc.display == "120"


def test_scientific_functions_radians_toggle():
    calc = Calculator()
    feed(calc, "DEG", "0", "cos")
    assert calc.angle_label == "RAD"
    assert calc.display == "1"
    feed(calc, "0", "sin")
    assert abs(float(calc.display)) < 1e-9


def test_log_domain_error():
    calc = Calculator()
    feed(calc, "0", "ln")
    assert calc.display == "Error"
    calc.clear()
    feed(calc, "1", "0", "0", "log")
    assert calc.display == "2"


def test_power_operator():
    calc = Calculator()
    feed(calc, "2", "^", "1", "0", "=")
    assert calc.display == "1024"
    feed(calc, "C", "9", "^", ".", "5", "=")
    assert calc.display == "3"


def test_constants_pi_and_e():
    calc = Calculator()
    feed(calc, "π")
    assert calc.display.startswith("3.141592653")
    feed(calc, "C", "e")
    assert calc.display.startswith("2.718281828")


def test_memory_add_recall_and_clear_survives_c():
    calc = Calculator()
    feed(calc, "5", "M+")
    assert calc.has_memory
    assert calc.expression == "M = 5"
    feed(calc, "C")  # C must not clear memory; only MC does.
    assert calc.has_memory
    feed(calc, "MR")
    assert calc.display == "5"
    feed(calc, "MC")
    assert not calc.has_memory
    feed(calc, "MR")  # nothing stored: no-op
    assert calc.display == "5"


def test_memory_accumulates_and_subtracts():
    calc = Calculator()
    feed(calc, "1", "0", "M+", "3", "M−", "MR")
    assert calc.display == "7"


def test_memory_recall_feeds_into_calculation():
    calc = Calculator()
    feed(calc, "5", "M+", "C", "2", "+", "MR", "=")
    assert calc.display == "7"
    assert calc.expression == "2 + 5 ="


def test_operator_after_memory_recall_keeps_pending_operation():
    calc = Calculator()
    feed(calc, "5", "M+", "C", "2", "+", "MR", "+", "3", "=")
    assert calc.display == "10"
    assert calc.expression == "7 + 3 ="


def test_operator_after_memory_add_keeps_pending_operation():
    calc = Calculator()
    feed(calc, "2", "+", "3", "M+", "+", "4", "=")
    assert calc.display == "9"
    assert calc.expression == "5 + 4 ="


def test_operator_after_function_result_keeps_pending_operation():
    calc = Calculator()
    feed(calc, "2", "+", "9", "√", "+", "4", "=")
    assert calc.display == "9"
    assert calc.expression == "5 + 4 ="


def test_calculate_helpers():
    from decimal import Decimal

    assert calculate(Decimal("2"), "*", Decimal("3")) == Decimal("6")
    assert format_number(Decimal("1.500")) == "1.5"
    try:
        calculate(Decimal("1"), "/", Decimal("0"))
    except ZeroDivisionError:
        pass
    else:
        raise AssertionError("division by zero should raise")


def test_ui_builds_without_errors():
    # Importing main must expose the Flet entry point and grid layout.
    assert all(sum(row_spans) == 4 for _, row_spans in main.GRID)
    assert callable(main.main)


def test_dopagaki_palette_is_valid_hex():
    for _ in range(20):
        color = main.neon_color()
        assert color.startswith("#") and len(color) == 7
        int(color[1:], 16)  # raises if not hex
    assert main.hsv_hex(0, 1.0, 1.0) == "#FF0000"
    assert main.hsv_hex(120, 1.0, 1.0) == "#00FF00"
