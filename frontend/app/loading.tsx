import { Skeleton } from "@/components/ui/skeleton";

export default function Loading() {
  return (
    <div className="shell space-y-6 py-16">
      <Skeleton className="h-10 w-2/3 max-w-lg" />
      <Skeleton className="h-4 w-1/2 max-w-md" />
      <Skeleton className="h-[420px] w-full" />
    </div>
  );
}
