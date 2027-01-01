import { Component, Suspense, type ReactNode } from "react";

type Props = { exit: () => void; children: ReactNode };

export default class LabBoundary extends Component<Props> {
  state = { failed: false };
  static getDerivedStateFromError() {
    return { failed: true };
  }
  render() {
    const back = <button onClick={this.props.exit}>Back to workspace</button>;
    if (this.state.failed)
      return (
        <main className="wide">
          <p role="alert">
            Evaluation Lab is unavailable. Save your work before reloading.
          </p>
          {back}
        </main>
      );
    return (
      <Suspense
        fallback={
          <main className="wide">
            <p role="status">Opening Lab…</p>
            {back}
          </main>
        }
      >
        {this.props.children}
      </Suspense>
    );
  }
}
