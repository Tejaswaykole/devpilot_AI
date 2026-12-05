import { Calculator } from '../src/calculator';

const calc = new Calculator();
if (calc.add(2, 3) !== 5) {
  throw new Error('Calculator add failed');
}
