export function multiply(a, b) {
  return a * b;
}

export function average(nums) {
  // Logic bug: divides by nums.length + 1 instead of nums.length
  const sum = nums.reduce((acc, n) => acc + n, 0);
  return sum / (nums.length + 1);
}
