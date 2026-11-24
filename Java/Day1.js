let name3 = "Rahul";
let age5 = 25;
console.log(`My name is ${name3} and I am ${age5} years old.`);
let fruits = new Set(["Apple", "Mango", "Apple", "Banana"]);

function calculateReault(subject1, subject2, subject3) {
  const total = subject1 + subject2 + subject3;
  const average = total / 3;

  return {
    total: total,
    average: Number(average.toFixed(2)) // Rounds to 2 decimal places
  };
}

// Example usage:
const result = calculateReault(85, 90, 78);
console.log(result); 
// Output: { total: 253, average: 84.33 }

