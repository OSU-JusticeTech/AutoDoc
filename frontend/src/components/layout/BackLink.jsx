import { Link } from "react-router-dom";

function BackLink({ to, onClick, children }) {
  return (
    <Link className="bux-text-link autodoc-back-link" to={to} onClick={onClick}>
      <span className="bux-text-link__text">{children}</span>
    </Link>
  );
}

export default BackLink;
