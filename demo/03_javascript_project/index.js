import { multiply } from './calculator.js';
import { fetchUserAsync } from './userService.js';

console.log('Multiply 3 * 4 =', multiply(3, 4));
fetchUserAsync(1).then((u) => console.log('User:', u.name));
