"use client";

import Link from "next/link";

type HeaderProps = {
  onGetStarted?: () => void;
};

export function Header({ onGetStarted }: HeaderProps) {
  return (
    <header className="sticky top-0 z-50 w-full border-b border-outline-variant bg-surface/80 backdrop-blur-xl">
      <div className="mx-auto flex h-16 max-w-container-max items-center justify-between px-6 md:px-12">
        <Link href="/" className="flex items-center gap-2 transition-opacity hover:opacity-80">
          <span className="material-symbols-outlined text-primary" style={{ fontVariationSettings: "'FILL' 1" }}>
            terminal
          </span>
          <span className="text-headline-md font-bold tracking-tighter text-primary">Deployr</span>
        </Link>
        <button
          type="button"
          onClick={onGetStarted}
          className="rounded bg-primary px-4 py-2 text-label-md font-medium text-on-primary transition-colors hover:bg-primary-fixed"
        >
          Get Started
        </button>
      </div>
    </header>
  );
}
