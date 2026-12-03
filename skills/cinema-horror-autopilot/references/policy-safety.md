# Policy and safety notes (verify against current official pages before each launch)

## YouTube
- **Mass-produced / repetitive content** can lose monetization (YouTube's "inauthentic content" policy, July 2025 update); AI itself is not banned. The policy applies to the whole channel. Fix: unique stories, a real creative contribution, human review.
- **Altered/synthetic disclosure:** the API field is `status.containsSyntheticMedia` (videos.insert / videos.update, available since 30 Oct 2024). Set it explicitly; disclose when unsure.
- **Unverified API projects** (created after 28 Jul 2020): uploads are forced to private until the project passes an audit. Plan for manual publishing in YouTube Studio.
- **Quota:** default 10,000 units/day per Google Cloud project, shared by all channels using that project. `videos.insert` and `search.list` have separate quota buckets. Comment/reply inserts cost 50 units each. Do not create extra projects to dodge limits; request more quota instead.
- **Do not download videos/subtitles of other creators** (yt-dlp) for research; use the Data API for public metadata.
- Never auto-post comment replies without approval; start with drafts.

## Facebook
- Meta penalizes accounts that repost or mostly publish unoriginal content (crackdown announced July 2025): lost monetization and reduced reach. Ads monetization is invitation-based and thresholds differ by program and country; check the page's Professional Dashboard. Do not post the identical file everywhere.

## Voices, images, music
- `edge-tts` is an unofficial route into Microsoft's read-aloud service: acceptable for tests, avoid as the production voice of a monetized channel. Prefer Gemini TTS (official API), Azure Speech, or local Kokoro (Apache-2.0).
- ElevenLabs free plan: no commercial use, attribution required; paid plans include a commercial license. Check the current terms.
- Image/stock/music sources: keep `assets_license.csv` (file, source, license, URL). Do not use assets whose terms you did not read. Bundled fonts Poppins are under the SIL Open Font License.

## Account safety
- Use separate low-privilege accounts for automation; never give an agent the main Google login; read-only first; human approval for post/delete/payments.
- Rotate any key that was pasted into a chat.
