import { describe, expect, it } from "vitest";
import { cn } from "@/lib/utils";

describe("FirstNote UI utilities", () => {
  it("merges Tailwind utility classes deterministically", () => {
    expect(cn("px-2 py-1", "px-4")).toBe("py-1 px-4");
  });
});

