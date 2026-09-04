import { cn } from "@/lib/cn";

export function Skeleton({ className }: { className?: string }) {
  return (
    <div className={cn("relative overflow-hidden rounded-md bg-raised", className)}>
      <div className="absolute inset-0 animate-sweep bg-gradient-to-r from-transparent via-surface/70 to-transparent" />
    </div>
  );
}
