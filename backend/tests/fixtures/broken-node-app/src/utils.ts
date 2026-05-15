export function brokenParse(value: string): number {
  // returns string instead of number
  return value as unknown as number;
}

export const API_KEY = "sk-test-fake-key-should-be-redacted-in-logs";
