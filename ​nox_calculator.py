import re


def _fmt(num: float) -> str:
    return str(int(num)) if float(num).is_integer() else f"{num:.4f}".rstrip("0").rstrip(".")


def solve_with_steps(prompt: str, lang: str = "ar") -> str | None:
    text = (prompt or "").strip().lower()
    replacements = {
        "×": "*", "÷": "/", "x": "*",
        "زائد": "+", "ناقص": "-", "ضرب": "*", "على": "/", "قسمة": "/",
        "plus": "+", "minus": "-", "times": "*", "divided by": "/",
    }
    for k, v in replacements.items():
        text = text.replace(k, f" {v} ")

    match = re.search(r"(\d+(?:\.\d+)?(?:\s*[\+\-\*/]\s*\d+(?:\.\d+)?)+)", text)
    if not match:
        return None

    tokens = match.group(1).split()
    steps = []
    step = 1

    try:
        i = 0
        while i < len(tokens):
            if tokens[i] in ("*", "/"):
                a, op, b = float(tokens[i - 1]), tokens[i], float(tokens[i + 1])
                if op == "/" and b == 0:
                    return "⚠️ Division by zero is not allowed."
                res = a * b if op == "*" else a / b
                op_tex = r"\times" if op == "*" else r"\div"
                steps.append(f"- Step {step}: ${_fmt(a)} {op_tex} {_fmt(b)} = {_fmt(res)}$")
                step += 1
                tokens[i - 1 : i + 2] = [_fmt(res)]
                i = 0
            else:
                i += 1

        i = 0
        while i < len(tokens):
            if tokens[i] in ("+", "-"):
                a, op, b = float(tokens[i - 1]), tokens[i], float(tokens[i + 1])
                res = a + b if op == "+" else a - b
                steps.append(f"- Step {step}: ${_fmt(a)} {op} {_fmt(b)} = {_fmt(res)}$")
                step += 1
                tokens[i - 1 : i + 2] = [_fmt(res)]
                i = 0
            else:
                i += 1

        final_val = tokens[0]
        labels = {
            "ar": f"🧮 **الحل بالخطوات:**\n" + "\n".join(steps) + f"\n✅ **الناتج:** `{final_val}`",
            "en": f"🧮 **Step-by-step:**\n" + "\n".join(steps) + f"\n✅ **Result:** `{final_val}`",
            "am": f"🧮 **አፈታት በደረጃ፦**\n" + "\n".join(steps) + f"\n✅ **ውጤት፦** `{final_val}`",
        }
        return labels.get(lang, labels["en"])
    except Exception:
        return None
