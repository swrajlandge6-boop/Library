file = open("students.txt", 'w')
file.write("Student Name: Rahule\n")
file.write("Student \n")
file.close()
enc = "utf-8"
with open("students.txt", "w", encoding=enc) as file:
   file.write("rahul\npriya\n")

with open("students.txt", "a", encoding=enc) as file:
    file.write("amit\nsneha\n")

with open("students.txt", "r", encoding=enc) as file:
    print(file.read())

a = input("Enter your number: ")
b = input("Enter your number: ")
def find_bigger(a, b):
    if a > b:
        return a
    elif a < b:
        return b
    else:
        return "Both numbers are equal"
result = find_bigger(a, b)
print(result)

list = ["running", "stopped", "running", "stopped", "running", "running", "stopped"]
print(f"The machine that are running are {list.count('running')}")
print(f"The machine that are stopped are {list.count('stopped')}")

a=input("Enter your number: ")
b=input("Enter your number: ")
try:
    print(f"The division of {a} and {b} is {int(a)/int(b)}")
except ZeroDivisionError:
    print("Error: Division by zero is not allowed.")

try:
    a=int(input("Enter your number: "))
    b=int(input("Enter your number: "))
except ValueError:
    print("Error: Please enter non-negative integers.")
else:
    print(f"The division of {a} and {b} is {a/b}")

try:
    a=int(input("Enter your number: "))
    b=int(input("Enter your number: "))
    print(f"The division of {a} and {b} is {a/b}")
except Exception:
    print("An error occurred...")

finally:
    print("This block will always execute.")
balance = 5000

try:
    withdrawal_amount = int(input("Enter the amount to withdraw: "))
except ValueError:
    print("Error: Please enter a valid numeric amount.")
else:
    if withdrawal_amount <= 0:
        print("Error: Withdrawal amount cannot be negative.")
    elif withdrawal_amount > balance:
        print("Error: Withdrawal amount is greater than the balance.")
    else:
        balance -= withdrawal_amount
        print(f"Withdrawal successful. Remaining balance: {balance}")