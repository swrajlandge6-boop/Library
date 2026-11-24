# def add(a,b):
#         print(a+b)
# x=add(2,3)
# print(x)


# def multiply(a,b):
#     return a*b
# x=multiply(5,5)
# print(x)


# def count_down(n):
#     if n==0:
#         print("Done")
#     else:
#         print(n)
#         count_down(n-1)
# count_down(10)


# def factorial(n):
#     if n==1 or n==0:
#         return 1
#     else:
#         return n*factorial(n-1)
# print(factorial(5))


# count=10
# def append_count():
#     count=5
#     print(count)
# append_count()
# print(count)

# x=10
# def test():
#         print(x)
#         x=20
# test()


# x=100
# def test1():
#         y=x+10
#         print(y)
# test1()


# x=1
# def fun():
#     global x
#     x=2
#     x=x+3
#     print(x)
# fun()
# print(x)



# def test():
#         print("Hello")
#         return 10
#         print("Python")
# x=test()
# print(x)

# def calculate(x):
#         x=x+5
#         print(x)
#         return x*2
# a=calculate(10)
# print(a)
# print(calculate(a))

# square=lambda x:x*x
# print(square(6))

# triple= lambda x:x*3
# print(triple(4))


# def discount(price,discount):
#     discount_amount = price * (discount/100)
#     final_price=price-discount_amount
#     print(final_price)

# discount(2000,50)

# name=input("Enter student name: ")
# print(name)
# file=open("filename","mode")
# file=open("student.txt","w")
# file.write("Rahul")
# # file.close()
# file = open("student.txt", "w")
# file.write("Student Name: Swraj\n")
# file.write("Student Name: Anway\n")
# file.write("Student Name: Shrayash\n")
# file.close()

# students = ["Shivam", "Sachin", "Vidit"]
# file = open("students.txt", "w")
# for name in students:
#     file.write(name + "\n")
# file.close()
# file = open("student.txt", "r")
# data = file.read()
# print(data)
# file.close()



# file=open("student.txt","r")
# first_line=file.readline()
# secound_line=file.readline()
# print(first_line)
# print(secound_line)
# file.close
# file=open("student.txt","r")
# line=file.readlines()
# print(line)
# # file.close()


# file=open("student.txt","r+")
# data=file.read()
# print(data)
# file.write("\n Python Course")
# file.close()
# with open("student.txt")
