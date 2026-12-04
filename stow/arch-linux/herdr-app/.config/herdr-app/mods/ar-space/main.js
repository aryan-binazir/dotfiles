// Records the space shown before this one, for ar-prefix's last-space key. It draws
// nothing: it is a 1px block in the `ar` layout, because only a shown mod runs and
// a mod cannot import another's files.

import { View, div } from "gpui-kit";
import { focused, setShared, shared } from "herdr";

export default class ArSpace extends View {
  render() {
    const now = focused()?.space;
    const seen = shared("ar.space") ?? {};
    if (now && now !== seen.current) setShared("ar.space", { current: now, previous: seen.current });
    return div();
  }
}
