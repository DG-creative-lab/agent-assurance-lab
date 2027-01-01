// Compile only. These diagnostics must remain active throughout the migration.
declare function Summary(props: {
  count: number;
  label: string;
}): React.ReactNode;
declare const selected: { count: number } | null;

// @ts-expect-error -- React props must match their declared type.
<Summary count="1" label="Cases" />;
// @ts-expect-error -- A required field cannot be omitted.
<Summary count={1} />;
// @ts-expect-error -- No result is selected during initial load.
<Summary count={selected.count} label="Cases" />;
