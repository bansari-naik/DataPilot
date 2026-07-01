import { cn } from "@/lib/utils";

interface LogoProps {
  size?: "sm" | "md" | "lg";
  showWordmark?: boolean;
  className?: string;
}

const sizes = {
  sm: { box: "w-8 h-8", icon: 14, text: "text-[14px]" },
  md: { box: "w-9 h-9", icon: 16, text: "text-[15px]" },
  lg: { box: "w-11 h-11", icon: 20, text: "text-[18px]" },
} as const;

export function Logo({ size = "md", showWordmark = true, className }: LogoProps) {
  const s = sizes[size];

  return (
    <span className={cn("inline-flex items-center gap-2.5 no-underline", className)}>
      {/* Rounded square app icon */}
      <span
        className={cn(
          s.box,
          "relative flex items-center justify-center rounded-[10px] shrink-0",
          "bg-gradient-to-br from-indigo-500 to-violet-600",
          "shadow-[0_1px_2px_rgba(99,102,241,0.3),inset_0_1px_0_rgba(255,255,255,0.15)]",
        )}
        aria-hidden="true"
      >
        {/* Subtle inner highlight */}
        <span className="absolute inset-0 rounded-[10px] bg-gradient-to-b from-white/15 to-transparent pointer-events-none" />

        {/* Icon: abstract data-pipeline / flight path */}
        <svg
          width={s.icon}
          height={s.icon}
          viewBox="0 0 24 24"
          fill="none"
          stroke="white"
          strokeWidth="2.2"
          strokeLinecap="round"
          strokeLinejoin="round"
          className="relative z-10"
        >
          {/* Data points connected by flowing path */}
          <circle cx="5" cy="12" r="2.2" fill="white" stroke="none" opacity="0.9" />
          <circle cx="12" cy="6" r="2.2" fill="white" stroke="none" opacity="0.9" />
          <circle cx="19" cy="12" r="2.2" fill="white" stroke="none" opacity="0.9" />
          <circle cx="12" cy="18" r="2.2" fill="white" stroke="none" opacity="0.9" />
          {/* Flow lines */}
          <path d="M7 11.5 L10 7.5" strokeWidth="1.8" opacity="0.6" />
          <path d="M14 7.5 L17 11.5" strokeWidth="1.8" opacity="0.6" />
          <path d="M17 12.5 L14 16.5" strokeWidth="1.8" opacity="0.6" />
          <path d="M10 16.5 L7 12.5" strokeWidth="1.8" opacity="0.6" />
          {/* Center AI sparkle */}
          <path d="M12 9.5 L12 10.5 M12 13.5 L12 14.5 M9.5 12 L10.5 12 M13.5 12 L14.5 12" strokeWidth="1.5" opacity="0.5" />
        </svg>
      </span>

      {showWordmark && (
        <span
          className={cn(
            s.text,
            "font-bold tracking-tight text-zinc-900 select-none",
          )}
        >
          DataPilot
        </span>
      )}
    </span>
  );
}
