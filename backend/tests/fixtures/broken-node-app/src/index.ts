import { add } from "./math";

// Intentional errors for repair-agent testing
const count: number = "not-a-number";
const total = add(1, 2, 3);

export function main(): void {
  console.log(count, total);
}

main();
