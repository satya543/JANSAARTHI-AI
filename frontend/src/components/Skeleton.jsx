import { Loader2, CheckCircle2 } from 'lucide-react';

const SHIMMER =
  'animate-pulse bg-gradient-to-r from-[#E8F1FA] via-[#F5F9FC] to-[#E6F4EF] motion-reduce:animate-none';

export function PageLoading({ label = 'Loading workspace...' }) {
  return (
    <div className="flex min-h-[260px] flex-col items-center justify-center gap-3 rounded-3xl border border-[#10243A]/10 bg-white p-8">
      <Loader2 className="h-7 w-7 animate-spin text-[#176B52] motion-reduce:animate-none" />
      <p className="text-sm font-medium text-[#607184]">{label}</p>
    </div>
  );
}

export function SectionLoading({ rows = 3 }) {
  return (
    <div className="space-y-3 rounded-2xl border border-[#10243A]/10 bg-white p-5">
      {Array.from({ length: rows }).map((_, i) => (
        <div key={i} className={`h-4 rounded-full ${SHIMMER} ${i === rows - 1 ? 'w-2/3' : 'w-full'}`} />
      ))}
    </div>
  );
}

export function SchemeCardSkeleton({ count = 4 }) {
  return (
    <div className="grid gap-4 md:grid-cols-2">
      {Array.from({ length: count }).map((_, i) => (
        <div key={i} className="rounded-3xl border border-[#10243A]/10 bg-white p-6 space-y-3">
          <div className="flex gap-2">
            <div className={`h-5 w-20 rounded-full ${SHIMMER}`} />
            <div className={`h-5 w-24 rounded-full ${SHIMMER}`} />
          </div>
          <div className={`h-6 w-3/4 rounded-lg ${SHIMMER}`} />
          <div className={`h-4 w-full rounded-lg ${SHIMMER}`} />
          <div className={`h-4 w-5/6 rounded-lg ${SHIMMER}`} />
        </div>
      ))}
    </div>
  );
}

export function DocumentCardSkeleton({ count = 3 }) {
  return (
    <div className="space-y-3">
      {Array.from({ length: count }).map((_, i) => (
        <div key={i} className="flex items-center gap-3 rounded-2xl border border-[#10243A]/10 bg-white p-4">
          <div className={`h-10 w-10 shrink-0 rounded-full ${SHIMMER}`} />
          <div className="flex-1 space-y-2">
            <div className={`h-4 w-1/2 rounded ${SHIMMER}`} />
            <div className={`h-3 w-1/3 rounded ${SHIMMER}`} />
          </div>
        </div>
      ))}
    </div>
  );
}

export function DashboardSkeleton() {
  return (
    <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
      {Array.from({ length: 4 }).map((_, i) => (
        <div key={i} className="rounded-2xl border border-[#10243A]/10 bg-white p-5 space-y-3">
          <div className={`h-4 w-24 rounded ${SHIMMER}`} />
          <div className={`h-8 w-16 rounded-lg ${SHIMMER}`} />
        </div>
      ))}
    </div>
  );
}

export function ChatMessageSkeleton() {
  return (
    <div className="flex gap-3">
      <div className={`h-8 w-8 shrink-0 rounded-full ${SHIMMER}`} />
      <div className="w-2/3 space-y-2 rounded-2xl border border-[#10243A]/10 bg-white p-4">
        <div className={`h-3.5 w-full rounded ${SHIMMER}`} />
        <div className={`h-3.5 w-4/5 rounded ${SHIMMER}`} />
      </div>
    </div>
  );
}

export function FormAssistantLoading() {
  return <SectionLoading rows={5} />;
}

export function TableLoading({ rows = 5 }) {
  return (
    <div className="space-y-2 rounded-2xl border border-[#10243A]/10 bg-white p-4">
      {Array.from({ length: rows }).map((_, i) => (
        <div key={i} className={`h-10 w-full rounded-xl ${SHIMMER}`} />
      ))}
    </div>
  );
}

export function InlineButtonLoading({ label = 'Processing...' }) {
  return (
    <span className="inline-flex items-center gap-2">
      <Loader2 className="h-4 w-4 animate-spin motion-reduce:animate-none" />
      <span>{label}</span>
    </span>
  );
}

export function OCRProcessingIndicator({ stage = 'uploading' }) {
  const steps = [
    { id: 'uploading', label: 'Uploading & securing document in private vault' },
    { id: 'ocr', label: 'Running Tesseract OCR (EN / HI / TE) & extracting fields' },
  ];
  return (
    <div className="rounded-2xl border border-[#245B9B]/20 bg-[#F5F9FC] p-3.5 space-y-2">
      {steps.map((s) => {
        const active = stage === s.id;
        const done = stage === 'ocr' && s.id === 'uploading';
        return (
          <div key={s.id} className="flex items-center gap-2 text-xs">
            {done ? (
              <CheckCircle2 className="h-4 w-4 text-[#176B52]" />
            ) : active ? (
              <Loader2 className="h-4 w-4 animate-spin text-[#245B9B] motion-reduce:animate-none" />
            ) : (
              <span className="h-2 w-2 rounded-full bg-[#10243A]/20 ml-1 mr-1" />
            )}
            <span className={active || done ? 'font-semibold text-[#10243A]' : 'text-[#607184]'}>
              {s.label}
            </span>
          </div>
        );
      })}
    </div>
  );
}

export function SkeletonCard() {
  return (
    <div className="rounded-2xl border border-[#10243A]/10 bg-white p-5 space-y-3">
      <div className={`h-4 w-1/3 rounded ${SHIMMER}`} />
      <div className={`h-7 w-1/2 rounded-lg ${SHIMMER}`} />
      <div className={`h-3.5 w-3/4 rounded ${SHIMMER}`} />
    </div>
  );
}

export function SkeletonList({ count = 3 }) {
  return <SchemeCardSkeleton count={count} />;
}
