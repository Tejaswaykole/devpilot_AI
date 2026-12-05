import { Calculator } from './calculator';
import { getUser } from './userService';

async function main() {
  const calc = new Calculator();
  console.log('Sum:', calc.add(2, 5));
  const res = await getUser(1);
  console.log('User:', res.data.name);
}

void main();
