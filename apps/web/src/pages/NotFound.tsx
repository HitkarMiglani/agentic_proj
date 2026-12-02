import { ArrowLeft, Compass } from "lucide-react";
import { Link } from "react-router-dom";
import { Empty } from "../components/ui";

export function NotFound({ message }: { message?: string }) {
  return (
    <div className="grid min-h-screen place-items-center p-6">
      <div className="w-full max-w-[440px]">
        <Empty
          icon={<Compass size={26} strokeWidth={1.5} />}
          text={message ?? "We couldn't find that page."}
          action={
            <Link className="btn btn-secondary" to="/">
              <ArrowLeft size={16} strokeWidth={1.6} /> Back to Home
            </Link>
          }
        />
      </div>
    </div>
  );
}
