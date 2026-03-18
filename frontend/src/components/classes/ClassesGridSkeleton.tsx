export function ClassesGridSkeleton() {
  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 gap-6">
      {Array.from({ length: 6 }).map((_, index) => (
        <div
          key={index}
          className="rounded-xl border border-gray-200 bg-white p-5 shadow-sm"
          aria-hidden="true"
        >
          <div className="h-4 w-2/3 animate-pulse rounded bg-gray-200" />
          <div className="mt-3 h-6 w-1/3 animate-pulse rounded bg-gray-100" />
          <div className="mt-6 h-4 w-1/2 animate-pulse rounded bg-gray-100" />
          <div className="mt-3 h-8 w-12 animate-pulse rounded bg-gray-200" />
        </div>
      ))}
    </div>
  );
}
