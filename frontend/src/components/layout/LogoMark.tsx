export function LogoMark({ className = "h-8 w-8" }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 36 36"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={className}
      aria-hidden="true"
    >
      <rect width="36" height="36" rx="10" fill="#0F766E" />
      <path
        d="M10.5 19.2L25.2 11.2L20.4 25.5L16.6 20.4L10.5 19.2Z"
        stroke="white"
        strokeWidth="2.1"
        strokeLinejoin="round"
      />
      <path
        d="M16.6 20.4L25.2 11.2"
        stroke="#99F6E4"
        strokeWidth="1.8"
        strokeLinecap="round"
      />
    </svg>
  );
}

