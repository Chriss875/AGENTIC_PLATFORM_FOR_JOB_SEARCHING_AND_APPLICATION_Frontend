import Image from "next/image";
import { Mail } from "lucide-react";

export default function MailAvatar({ logo }: { logo: string | null }) {
  return logo ? (
    <Image src={logo} alt="" width={36} height={36}
      className="size-9 shrink-0 rounded-full bg-white object-contain p-1" />
  ) : (
    <span className="flex size-9 shrink-0 items-center justify-center rounded-full bg-zinc-100 text-zinc-600">
      <Mail size={18} aria-hidden="true" />
    </span>
  );
}
