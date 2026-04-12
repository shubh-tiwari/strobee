import ReactMarkdown from "react-markdown";

interface Props {
  content: string;
}

export default function Markdown({ content }: Props) {
  return (
    <div className="text-[13px] leading-relaxed prose prose-sm prose-slate max-w-none
      prose-p:mb-1.5 prose-li:mb-0.5 prose-headings:mb-1 prose-headings:mt-2
      prose-strong:text-slate-900 prose-code:text-indigo-600 prose-code:bg-slate-100
      prose-code:px-1 prose-code:py-0.5 prose-code:rounded prose-code:text-xs
      prose-pre:bg-slate-900 prose-pre:text-slate-100 prose-pre:rounded-lg prose-pre:text-xs">
      <ReactMarkdown>{content}</ReactMarkdown>
    </div>
  );
}
