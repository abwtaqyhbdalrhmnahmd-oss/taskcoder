"""Offline Python task templates for common first-year IT lab exercises."""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class OfflineTemplate:
    name: str
    keywords: tuple[str, ...]
    code: str


def _normalize(text: str) -> str:
    text = text.lower().strip()
    text = re.sub(r"[إأآا]", "ا", text)
    text = re.sub(r"ة", "ه", text)
    text = re.sub(r"ى", "ي", text)
    text = re.sub(r"[\u064b-\u065f]", "", text)  # strip Arabic diacritics
    return text


TEMPLATES: list[OfflineTemplate] = [
    OfflineTemplate(
        name="رسالة ترحيبية (Welcome / Hello World)",
        keywords=(
            "ترحيب",
            "ترحيبيه",
            "رساله ترحيب",
            "اهلا",
            "مرحبا",
            "hello",
            "welcome",
            "greeting",
            "هاي",
            "السلام عليكم",
        ),
        code='''name = input("Enter your name (or press Enter to skip): ").strip()

if name:
    print(f"Welcome, {name}! Have a great day!")
else:
    print("Hello! Welcome to Python programming!")
''',
    ),
    OfflineTemplate(
        name="طباعة الاسم والعمر",
        keywords=("اسمك وعمرك", "الاسم والعمر", "الاسم والسن", "name and age", "اسمي", "بيانات شخص"),
        code='''name = input("Enter your name: ").strip()
age = int(input("Enter your age: "))

print(f"Hello {name}, you are {age} years old.")
print(f"In 5 years, you will be {age + 5} years old.")
''',
    ),
    OfflineTemplate(
        name="جمع وضرب رقمين",
        keywords=("اجمع رقمين", "جمع رقمين", "ضرب رقمين", "اجمع", "تجمع", "جمع", "اضرب", "تضرب", "ضرب", "sum", "product", "add", "multiply"),
        code='''num1 = float(input("Enter the first number: "))
num2 = float(input("Enter the second number: "))

total = num1 + num2
product = num1 * num2

print("Sum:", total)
print("Product:", product)
''',
    ),
    OfflineTemplate(
        name="آلة حاسبة بسيطة",
        keywords=("اله حاسبه", "حاسبه", "calculator", "عمليات حسابيه", "قسمه", "طرح"),
        code='''num1 = float(input("Enter first number: "))
op = input("Enter operator (+, -, *, /): ").strip()
num2 = float(input("Enter second number: "))

if op == "+":
    print("Result:", num1 + num2)
elif op == "-":
    print("Result:", num1 - num2)
elif op == "*":
    print("Result:", num1 * num2)
elif op == "/":
    if num2 == 0:
        print("Error: Cannot divide by zero.")
    else:
        print("Result:", num1 / num2)
else:
    print("Invalid operator.")
''',
    ),
    OfflineTemplate(
        name="زوجي ولا فردي",
        keywords=("زوجي", "فردي", "even", "odd"),
        code='''n = int(input("Enter an integer: "))

if n % 2 == 0:
    print(f"{n} is Even")
else:
    print(f"{n} is Odd")
''',
    ),
    OfflineTemplate(
        name="أكبر رقم من 3 أرقام",
        keywords=("اكبر رقم", "اعلي رقم", "3 ارقام", "ثلاث ارقام", "ثلاثه ارقام", "largest", "max of 3", "maximum"),
        code='''a = float(input("Enter first number: "))
b = float(input("Enter second number: "))
c = float(input("Enter third number: "))

largest = max(a, b, c)
print("Largest number is:", largest)
''',
    ),
    OfflineTemplate(
        name="مضروب رقم (Factorial)",
        keywords=("مضروب", "factorial", "فاكتوريال"),
        code='''n = int(input("Enter a non-negative integer: "))

if n < 0:
    print("Factorial is not defined for negative numbers.")
else:
    fact = 1
    for i in range(1, n + 1):
        fact *= i
    print(f"Factorial of {n} is: {fact}")
''',
    ),
    OfflineTemplate(
        name="جدول الضرب",
        keywords=("جدول الضرب", "جدول ضرب", "multiplication table"),
        code='''n = int(input("Enter a number for its multiplication table: "))

for i in range(1, 13):
    print(f"{n} x {i} = {n * i}")
''',
    ),
    OfflineTemplate(
        name="سلسلة فيبوناتشي (Fibonacci)",
        keywords=("فيبوناتشي", "fibonacci", "fib"),
        code='''count = int(input("How many Fibonacci terms? "))

a, b = 0, 1
terms = []
for _ in range(max(count, 0)):
    terms.append(str(a))
    a, b = b, a + b

print("Fibonacci:", " ".join(terms))
''',
    ),
    OfflineTemplate(
        name="فحص الرقم الأولي (Prime)",
        keywords=("اولي", "prime"),
        code='''n = int(input("Enter an integer: "))

if n < 2:
    print(f"{n} is NOT prime")
else:
    is_prime = True
    for i in range(2, int(n ** 0.5) + 1):
        if n % i == 0:
            is_prime = False
            break
    print(f"{n} is Prime" if is_prime else f"{n} is NOT prime")
''',
    ),
    OfflineTemplate(
        name="عكس نص وفحص Palindrome",
        keywords=("عكس نص", "اعكس", "معكوس", "palindrome", "reverse string", "كلمه مقلوبه"),
        code='''text = input("Enter a word or sentence: ").strip()
reversed_text = text[::-1]

print("Reversed:", reversed_text)
cleaned = "".join(ch.lower() for ch in text if ch.isalnum())
if cleaned == cleaned[::-1]:
    print("It is a palindrome!")
else:
    print("It is NOT a palindrome.")
''',
    ),
    OfflineTemplate(
        name="متوسط الدرجات والتقدير",
        keywords=("درجات", "تقدير", "متوسط", "معدل", "grade", "average", "gpa"),
        code='''raw = input("Enter scores separated by spaces: ")
scores = [float(x) for x in raw.split()]

if not scores:
    print("No scores entered.")
else:
    avg = sum(scores) / len(scores)
    if avg >= 90:
        grade = "A+"
    elif avg >= 85:
        grade = "A"
    elif avg >= 75:
        grade = "B"
    elif avg >= 65:
        grade = "C"
    elif avg >= 50:
        grade = "D"
    else:
        grade = "F"
    print(f"Average: {avg:.2f}")
    print(f"Grade: {grade}")
''',
    ),
    OfflineTemplate(
        name="حساب المساحات (دائرة / مستطيل / مثلث)",
        keywords=("مساحه", "محيط", "دائره", "مستطيل", "مثلث", "area", "circle", "rectangle", "triangle"),
        code='''import math

print("Choose shape:")
print("1. Rectangle")
print("2. Circle")
print("3. Triangle")
choice = input("Enter choice (1/2/3): ").strip()

if choice == "1":
    w = float(input("Width: "))
    h = float(input("Height: "))
    print("Area:", w * h)
    print("Perimeter:", 2 * (w + h))
elif choice == "2":
    r = float(input("Radius: "))
    print(f"Area: {math.pi * r * r:.2f}")
    print(f"Circumference: {2 * math.pi * r:.2f}")
elif choice == "3":
    b = float(input("Base: "))
    h = float(input("Height: "))
    print("Area:", 0.5 * b * h)
else:
    print("Invalid choice.")
''',
    ),
    OfflineTemplate(
        name="تحويل درجة الحرارة",
        keywords=("حراره", "سيليزيوس", "فهرنهايت", "celsius", "fahrenheit", "temperature"),
        code='''c = float(input("Enter temperature in Celsius: "))
f = (c * 9 / 5) + 32
k = c + 273.15

print(f"Fahrenheit: {f:.2f} F")
print(f"Kelvin: {k:.2f} K")
''',
    ),
    OfflineTemplate(
        name="عد الحروف والكلمات",
        keywords=("عد الحروف", "عدد الكلمات", "عدد الحروف", "count words", "count characters", "words"),
        code='''text = input("Enter a sentence: ")
words = text.split()
chars_no_space = len(text.replace(" ", ""))

print("Words:", len(words))
print("Characters (with spaces):", len(text))
print("Characters (without spaces):", chars_no_space)
''',
    ),
    OfflineTemplate(
        name="ترتيب قائمة أرقام",
        keywords=("ترتيب", "فرز", "قائمه ارقام", "sort", "list"),
        code='''raw = input("Enter numbers separated by spaces: ")
numbers = [float(x) for x in raw.split()]

print("Original:", numbers)
print("Ascending:", sorted(numbers))
print("Descending:", sorted(numbers, reverse=True))
''',
    ),
    OfflineTemplate(
        name="تحويل من عشري لثنائي",
        keywords=("ثنائي", "باينري", "binary", "hex", "عشري", "octal", "decimal"),
        code='''n = int(input("Enter a decimal integer: "))

print("Binary:", bin(n)[2:] if n >= 0 else "-" + bin(n)[3:])
print("Octal:", oct(n)[2:] if n >= 0 else "-" + oct(n)[3:])
print("Hex:", hex(n)[2:].upper() if n >= 0 else "-" + hex(n)[3:].upper())
''',
    ),
    OfflineTemplate(
        name="موجب أو سالب أو صفر",
        keywords=("موجب", "سالب", "صفر", "positive", "negative", "zero"),
        code='''n = float(input("Enter a number: "))

if n > 0:
    print(f"{n} is Positive")
elif n < 0:
    print(f"{n} is Negative")
else:
    print("The number is Zero")
''',
    ),
    OfflineTemplate(
        name="مجموع الأرقام من 1 إلى N",
        keywords=("من 1 الي", "من 1 الى", "مجموع الارقام", "sum 1 to", "sum of n"),
        code='''n = int(input("Enter a positive integer N: "))

if n < 1:
    print("Please enter a number >= 1.")
else:
    total = sum(range(1, n + 1))
    print(f"Sum from 1 to {n} = {total}")
''',
    ),
    OfflineTemplate(
        name="تبديل رقمين (Swap)",
        keywords=("تبديل رقمين", "بدل رقمين", "تبديل", "بدل", "swap", "swap two"),
        code='''a = input("Enter first value (a): ")
b = input("Enter second value (b): ")

print(f"Before swap: a = {a}, b = {b}")
a, b = b, a
print(f"After swap:  a = {a}, b = {b}")
''',
    ),
]


def match_offline_template(prompt: str) -> OfflineTemplate | None:
    """Return the best matching offline template for a prompt, or None."""
    norm = _normalize(prompt)
    if not norm:
        return None

    best_template: OfflineTemplate | None = None
    best_score = 0

    for tmpl in TEMPLATES:
        score = 0
        for kw in tmpl.keywords:
            nkw = _normalize(kw)
            if nkw in norm:
                # Longer phrase matches earn higher weight
                score += max(2, len(nkw.split()) * 2)
        if score > best_score:
            best_score = score
            best_template = tmpl

    return best_template if best_score >= 2 else None
