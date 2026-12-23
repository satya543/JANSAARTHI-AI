export function SkeletonCard() {
  return (
    <div className="animate-pulse rounded-2xl border border-[#B7C5A5] bg-[#F5F2E8] p-5">
      <div className="h-3 w-1/3 rounded bg-[#DCE3C8]" />
      <div className="mt-3 h-7 w-1/2 rounded bg-[#DCE3C8]" />
      <div className="mt-4 h-3 w-full rounded bg-[#E8EDDC]" />
    </div>
  );
}

export function SkeletonList({ count = 3 }) {
  return (
    <div className="space-y-3">
      {Array.from({ length: count }).map((_, idx) => (
        <div
          key={idx}
          className="animate-pulse rounded-2xl border border-[#B7C5A5] bg-[#F5F2E8] p-4"
        >
          <div className="flex items-center justify-between">
            <div className="h-4 w-48 rounded bg-[#DCE3C8]" />
            <div className="h-5 w-20 rounded-full bg-[#E8EDDC]" />
          </div>
          <div className="mt-3 h-3 w-3/4 rounded bg-[#E8EDDC]" />
        </div>
      ))}
    </div>
  );
}
