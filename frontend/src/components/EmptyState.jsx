import { Inbox } from 'lucide-react';

export default function EmptyState({ icon, title, description, action }) {
  const IconComponent = icon || Inbox;
  return (
    <div className="flex flex-col items-center justify-center rounded-2xl border border-dashed border-[#B7C5A5] bg-[#F5F2E8] p-10 text-center">
      <div className="flex h-12 w-12 items-center justify-center rounded-full bg-[#DCE3C8] text-[#293F30]">
        <IconComponent className="h-5 w-5" />
      </div>
      <h3 className="font-heading mt-4 text-xl font-bold text-[#293F30]">{title}</h3>
      <p className="mt-1.5 max-w-md text-sm text-[#30352F]/75">{description}</p>
      {action && <div className="mt-5">{action}</div>}
    </div>
  );
}
