import { Link } from "react-router-dom";
import { Compass } from "lucide-react";
import { Empty } from "../components/ui";

export function NotFound({ message }: { message?: string }) {
  return (
    <div className="centered">
      <div className="card">
        <Empty
          icon={<Compass size={32} strokeWidth={1.5} />}
          text={message ?? "We couldn't find that page."}
          action={
            <Link className="btn btn-secondary" to="/">
              Back to Home
            </Link>
          }
        />
      </div>
    </div>
  );
}
