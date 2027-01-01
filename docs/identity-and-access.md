# Identity and model access

## Tess in motion

[Open the motion preview](http://127.0.0.1:8765/?studio#new) or choose **Tess in motion** in the personal workspace. The preview opens with the complete search transformation. Select any activity to preview it without sending a message. Pause freezes the mark. The operating system's reduced-motion setting gives each activity a still pose. Progress text remains available independently of the animation.

Tess uses the four rounded squares shared by YouTube Ad Agent and iwoca. The contours stay recognisable while their depth and spacing suggest a change of attention. Moving the inner contours farther than the outer ones borrows the sense of perspective from the publication's Op Art tunnels. The graphics use native SVG geometry. No image files from the reference collection are bundled or animated.

| State | Shape and timing | When it appears |
| --- | --- | --- |
| Ready | Nested squares turn slightly inward and settle in 6 seconds | New standalone chat. Navigation and history use the still mark. |
| Thinking | Four planes fold into a stack and unfold every 3.6 seconds | While a message is being processed, including offline planning |
| Searching | The four contours round from the centre out, scan as a tunnel and recover their corners from the outside in | While **Find context** searches local project sources |
| Reply | A single ripple travels outwards over 1.6 seconds | On a new assistant reply |

The **Find context** button keeps the same SVG and four contours mounted before, during and after a search. Results appear immediately. Even an instant response gets a short round trip of about 1.6 seconds. Longer searches sustain the shifting focal point until results arrive. The button label and availability follow the request independently. The app suspends animation offscreen or in a hidden tab. It adds no wait for effect.

### Asset notes

The [favicon](../web/public/icon.svg) uses light contours for the dark UI. The [motion geometry](../web/src/tess.mjs) preserves the shared 48 × 48 view box at rest. Centre it without cropping. Each contour uses a 2.5-unit stroke scaled with the icon's display size. The [browser component](../web/src/Identity.jsx) samples time in milliseconds with the display refresh cycle. Run `node --test web/tests/tess.test.mjs` to check loop seams, shape bounds and the resting silhouette. The search preview loops every 5.6 seconds, including a short hold at rest. The 400 × 300 review GIF samples the same geometry at 25 fps.

## Choose who pays

After installing the web dependencies, run the command from the repository root. Specify `PYTHON=.venv/bin/python` if needed.

| Mode | Start | Initial selection | Storage |
| --- | --- | --- | --- |
| [Personal](http://127.0.0.1:8765/#new) | `make workspace` | GPT-6.1 Terra when configured, otherwise Rules | `.local/projects/` |
| [Visitor demo](http://127.0.0.1:8767/#new) | `make demo` | Rules until a visitor connects | `.local/demo-projects/` |

**Personal.** A live turn can bill the developer account. Choose **Rules** in the composer for offline planning. The server reads an owner-only, untracked `.env.local` at startup. Use either a single unquoted `OPENAI_API_KEY` entry or `OPENAI_KEY_FILE` pointing to the absolute path of another private environment file containing that entry. Configuration files must be owned by the current user, have no group or other permissions (e.g. mode 0600) and be regular files. Restart after rotation or a path change. The server checks configuration locally. A visible model label does not confirm provider access or credit.

**Visitor demo.** The demo skips the personal key loader and refuses personal requests. Choose **Choose model** and connect a visitor's OpenAI or OpenRouter key. The tab holds a manually entered key in memory and passes it to the loopback server in an authorization header on live turns. Disconnect or reload to return to Rules. Avoid entering secrets in chat, project files or briefs.

Alternatively, **Connect OpenRouter** uses [PKCE](https://openrouter.ai/docs/guides/overview/auth/oauth). Check the provider's approval screen. The app requests a one-hour key with a $1 limit. These requested limits do not apply to pasted keys. The local process holds the exchanged key in memory for up to an hour. Reload drops the browser handle. Disconnect asks the server to forget it. Revoke keys with the provider if necessary.

Both live paths send planning fields including the request and relevant selected assumptions to the provider. Review context before sending. The direct [OpenAI model](https://developers.openai.com/api/docs/models/gpt-6.1-terra) route requests `store: false`. The [OpenRouter route](https://openrouter.ai/openai/gpt-6.1-terra) requests OpenAI as the sole upstream. Errors do not trigger automatic retries or switch the paying account. Check usage before retrying. The [synthetic memory study](investigation-agent.md) remains separate.

## Research probe funding

[Research probes](research-probes.md) have separate, per-run approval and billing. They can use a configured personal provider key or a one-time key on the user’s own loopback instance. The demo bypasses all owner keys. A chat key, OpenRouter connection or Rules setting does not automatically apply to probes.

## Limits of this proof of concept

Both services run on loopback without user authentication. **Stop the personal service before handing the machine to a visitor.** Other local programs or users can access it while running. Everyone using the same service shares a preview identity and plaintext history. Use public or sanitised data. Keep both ports private. Hosting needs verified users, separate visitor data, transport protection, credential handling and billing controls. Offline tests use provider doubles. The [OpenAI study](openai-memory-study.md) verified direct model access. Provider approval through OpenRouter and final billing remain unverified.
