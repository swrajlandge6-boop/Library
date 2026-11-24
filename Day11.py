import datetime as dt 
import random as random
# import My_Module

# My_Module.say_hello("Omkar")
# My_Module.say_bye("Omkar")
# from My_Module import person1
# from My_Module import course
# print(person1["age"])
# print(course["course"])

# import math as m
# result = m.sqrt(625)
# fact = m.factorial(5)
# print(result)
# print(fact)
# print(m.pi)

# dice = random.randint(1, 6)
# print(dice)

# print(dt.datetime.now())

services = ["EC2", "S3", "RDS", "Lambda"]

try:
    print(services[3])
except IndexError:
    print("Index out of range. Please check the index value.")
except ValueError:
    print("Value error occurred. Please enter a valid number.")\
