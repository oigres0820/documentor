interface AlertProps {
  type?: "error" | "info" | "warning";
  children: React.ReactNode;
}

export function Alert({ type = "info", children }: AlertProps) {
  return <div className={`dm-alert dm-alert-${type}`}>{children}</div>;
}
