import Markdown from "./Markdown";
import StrobeeLogo from "./StrobeeLogo";

interface Props {
  role: "user" | "assistant";
  content: string;
}

export default function ChatMessage({ role, content }: Props) {
  if (role === "user") {
    return (
      <div className="flex justify-end">
        <div className="max-w-[75%] bg-indigo-500 text-white rounded-[16px_16px_4px_16px] px-3.5 py-2.5 text-[13px] leading-relaxed shadow-sm">
          {content}
        </div>
      </div>
    );
  }

  return (
    <div className="flex gap-2">
      <StrobeeLogo size="sm" className="mt-0.5" />
      <div className="max-w-[75%] bg-white border border-slate-200 rounded-[4px_16px_16px_16px] px-3.5 py-2.5 shadow-sm">
        <Markdown content={content} />
      </div>
    </div>
  );
}
