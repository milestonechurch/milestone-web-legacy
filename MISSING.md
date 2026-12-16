# Missing pages

Paths from the inventory (sitemap.json status "none") with no Wayback capture, plus status "ok"
paths whose only saved capture is unusable (gzip body stored after a lossy UTF-8 decode; the
cdx-cache copy is identical, so it cannot be recovered offline). Each gets a 301
(with and without the trailing slash) in site/_redirects and vercel.json.

125 paths.

| path | sources | redirects to | rule used |
|---|---|---|---|
| /about/our-staff/member/435365/ | cdx-all-years, capture 20250829143838 unusable (corrupt gzip, no other copy) | /about/our-staff/ | nearest recovered ancestor (/about/our-staff/) |
| /arc/ | sitemap | / | no recovered ancestor or section -> / |
| /baptism-videos-next-steps/ | sitemap, google | / | no recovered ancestor or section -> / |
| /biblical-coaching/ | sitemap | / | no recovered ancestor or section -> / |
| /built-to-last-thank-you/ | sitemap | / | no recovered ancestor or section -> / |
| /built-to-last/ | sitemap | / | no recovered ancestor or section -> / |
| /campus-playback-saturday/ | sitemap | / | no recovered ancestor or section -> / |
| /ccc-2025-wednesday/ | sitemap | / | no recovered ancestor or section -> / |
| /central-live/ | sitemap | / | no recovered ancestor or section -> / |
| /champions-archive/ | sitemap | / | no recovered ancestor or section -> / |
| /chapel-playback/ | sitemap | / | no recovered ancestor or section -> / |
| /christmas-candlelight-celebration-shareables-2022/ | sitemap | / | no recovered ancestor or section -> / |
| /christmasoutreach/ | sitemap | / | no recovered ancestor or section -> / |
| /closer-kids-resources/ | sitemap | / | no recovered ancestor or section -> / |
| /closer/ | sitemap, capture 20250415201519 unusable (corrupt gzip, no other copy) | / | no recovered ancestor or section -> / |
| /college/ | sitemap | / | no recovered ancestor or section -> / |
| /connect/meet-jesus/faith-decisions/ | sitemap | /connect/meet-jesus/ | nearest recovered ancestor (/connect/meet-jesus/) |
| /connect/small-groups/leader-next-steps/ | sitemap | /connect/ | nearest recovered ancestor (/connect/) |
| /connect/small-groups/thank-you-interest/ | sitemap | /connect/ | nearest recovered ancestor (/connect/) |
| /connect/small-groups/thank-you-leaders/ | sitemap | /connect/ | nearest recovered ancestor (/connect/) |
| /connect/small-groups/thank-you-who-am-i-story/ | sitemap | /connect/ | nearest recovered ancestor (/connect/) |
| /connect/small-groups/training-videos/ | sitemap | /connect/ | nearest recovered ancestor (/connect/) |
| /connect/small-groups/united-leader/ | sitemap | /connect/ | nearest recovered ancestor (/connect/) |
| /daily-word-with-pastor-jeff/archive/ | sitemap | /daily-word-with-pastor-jeff/ | nearest recovered ancestor (/daily-word-with-pastor-jeff/) |
| /downloads/ | sitemap | / | no recovered ancestor or section -> / |
| /ds/ | sitemap | / | no recovered ancestor or section -> / |
| /easter-serve-team/ | sitemap | / | no recovered ancestor or section -> / |
| /easter-with-milestone-kids/ | sitemap | / | no recovered ancestor or section -> / |
| /elevate-message-archive/ | sitemap | / | no recovered ancestor or section -> / |
| /emotions-kids-resources/ | sitemap | / | no recovered ancestor or section -> / |
| /event/24193189-2026-12-19-christmas-candlelight-celebration/ | google | /events/ | /event(s)/* -> /events/ |
| /event/24250945-2026-12-12-2nd-saturday-serve/ | google | /events/ | /event(s)/* -> /events/ |
| /events/thank-you-event/ | sitemap | /events/ | nearest recovered ancestor (/events/) |
| /faith-decisions-haslet/ | sitemap | / | no recovered ancestor or section -> / |
| /faith-decisions-mckinney/ | sitemap | / | no recovered ancestor or section -> / |
| /fh-new-homepage/ | sitemap | / | no recovered ancestor or section -> / |
| /freebook/ | sitemap | / | no recovered ancestor or section -> / |
| /fruitopia-kids-resources/ | sitemap | / | no recovered ancestor or section -> / |
| /gt-playback/ | sitemap | / | no recovered ancestor or section -> / |
| /haslet-campus/newcomers-gathering-signup/ | sitemap | / | no recovered ancestor or section -> / |
| /holidaydashboard/ | sitemap | / | no recovered ancestor or section -> / |
| /https/milesministries/children/kids-resources/be-great-kids-archive/ | sitemap | / | no recovered ancestor or section -> / |
| /index/ | sitemap | / | no recovered ancestor or section -> / |
| /jump-link-from-page/ | sitemap | / | no recovered ancestor or section -> / |
| /jump-link-to-page/ | sitemap | / | no recovered ancestor or section -> / |
| /kids-playback/ | sitemap | / | no recovered ancestor or section -> / |
| /lead/ | sitemap | / | no recovered ancestor or section -> / |
| /lets-talk-family/ | sitemap | / | no recovered ancestor or section -> / |
| /lg-playback/ | sitemap | / | no recovered ancestor or section -> / |
| /live-backup/ | sitemap | / | no recovered ancestor or section -> / |
| /live-well-story/live-well-thank-you/ | sitemap | / | no recovered ancestor or section -> / |
| /mckinney-campus/mckinney-summer-splash-volunteer/ | sitemap | / | no recovered ancestor or section -> / |
| /mckinney-campus/small-groups-leader-gathering-mckinney/ | sitemap | / | no recovered ancestor or section -> / |
| /memorial/ | sitemap | / | no recovered ancestor or section -> / |
| /ministries/freedom/freedom-interest-thank-you/ | sitemap | /ministries/freedom/ | nearest recovered ancestor (/ministries/freedom/) |
| /ministries/freedom/thank-you-freedom/ | sitemap | /ministries/freedom/ | nearest recovered ancestor (/ministries/freedom/) |
| /ministries/local-outreach-mission-trips-fh-copy/ | sitemap | /ministries/ | nearest recovered ancestor (/ministries/) |
| /ministries/local-outreach-mission-trips/back-to-school-drive/ | sitemap | /ministries/ | nearest recovered ancestor (/ministries/) |
| /ministries/local-outreach-mission-trips/disaster-relief/ | sitemap | /ministries/ | nearest recovered ancestor (/ministries/) |
| /ministries/missions/dallas-tornado-relief/ | sitemap | /ministries/missions/ | nearest recovered ancestor (/ministries/missions/) |
| /ministries/restore/every-mans-battle-thank-you/ | sitemap | /ministries/restore/ | nearest recovered ancestor (/ministries/restore/) |
| /ministries/restore/warrior-group/thank-you-warrior-group/ | sitemap | /ministries/restore/ | nearest recovered ancestor (/ministries/restore/) |
| /ministries/stewardship/thank-you-fpu/ | sitemap | /ministries/ | nearest recovered ancestor (/ministries/) |
| /ministries/student-small-groups/ | google | /ministries/ | nearest recovered ancestor (/ministries/) |
| /ministries/students/student-plan-your-visit/student-plan-your-visit-thank-you/ | sitemap | /ministries/students/student-plan-your-visit/ | nearest recovered ancestor (/ministries/students/student-plan-your-visit/) |
| /ministries/women/summer-splash/summer-splash-volunteer-2019/ | sitemap | /ministries/women/ | nearest recovered ancestor (/ministries/women/) |
| /missions/hurricane-michael-relief/ | sitemap | / | no recovered ancestor or section -> / |
| /mya-playback/ | sitemap | / | no recovered ancestor or section -> / |
| /oru-admission-process/ | sitemap | / | no recovered ancestor or section -> / |
| /prayer-wall/ | sitemap, google | / | no recovered ancestor or section -> / |
| /privacy-policy/ | sitemap | / | no recovered ancestor or section -> / |
| /production-campuses-stream/ | sitemap | / | no recovered ancestor or section -> / |
| /production-weekly-band-practice/ | sitemap | / | no recovered ancestor or section -> / |
| /resi-live/ | sitemap | / | no recovered ancestor or section -> / |
| /residency-thank-you/ | sitemap | / | no recovered ancestor or section -> / |
| /resources/connect-online/ | sitemap, google | / | no recovered ancestor or section -> / |
| /resources/employment/thank-you-employment/ | sitemap | /resources/employment/ | nearest recovered ancestor (/resources/employment/) |
| /resources/media-requests/ | sitemap | / | no recovered ancestor or section -> / |
| /resources/media-requests/event-promotion/ | sitemap | / | no recovered ancestor or section -> / |
| /resources/media-requests/print--graphics--video-request/ | sitemap | / | no recovered ancestor or section -> / |
| /resources/media-requests/share-story/ | sitemap | / | no recovered ancestor or section -> / |
| /resources/media-requests/web-update/ | sitemap | / | no recovered ancestor or section -> / |
| /resources/social-shareables/ | sitemap | / | no recovered ancestor or section -> / |
| /resources/the-living-word/ | sitemap | / | no recovered ancestor or section -> / |
| /resources/water-baptism-class-thank-you/ | sitemap | / | no recovered ancestor or section -> / |
| /resources/water-baptism-sign-up/thank-you-water-baptism/ | sitemap | / | no recovered ancestor or section -> / |
| /resources/website-event-request/ | sitemap | / | no recovered ancestor or section -> / |
| /roundtable-sessions/ | sitemap | / | no recovered ancestor or section -> / |
| /sermon/from-barrenness-to-breakthrough/ | cdx-all-years | /messages/ | /sermon/* -> /messages/ |
| /sermon/hearing-god-in-your-circumstances/ | cdx-all-years | /messages/ | /sermon/* -> /messages/ |
| /sermon/make-the-most-of-every-opportunity/ | cdx-all-years | /messages/ | /sermon/* -> /messages/ |
| /serve-team-university/church-online-team-sign-up/ | sitemap | / | no recovered ancestor or section -> / |
| /serve-team-university/first-impressions-team/ | sitemap | / | no recovered ancestor or section -> / |
| /serve-team-university/first-impressions-team/communion/ | sitemap | / | no recovered ancestor or section -> / |
| /serve-team-university/first-impressions-team/first-responders/ | sitemap | / | no recovered ancestor or section -> / |
| /serve-team-university/first-impressions-team/greeters/ | sitemap | / | no recovered ancestor or section -> / |
| /serve-team-university/first-impressions-team/hospitality/ | sitemap | / | no recovered ancestor or section -> / |
| /serve-team-university/first-impressions-team/parking/ | sitemap | / | no recovered ancestor or section -> / |
| /serve-team-university/first-impressions-team/safety/ | sitemap | / | no recovered ancestor or section -> / |
| /serve-team-university/first-impressions-team/serve-team-hosts/ | sitemap | / | no recovered ancestor or section -> / |
| /serve-team-university/first-impressions-team/team-leads-and-directors/ | sitemap | / | no recovered ancestor or section -> / |
| /serve-team-university/first-impressions-team/worship-center-prep/ | sitemap | / | no recovered ancestor or section -> / |
| /serve-team-university/production-team/ | sitemap | / | no recovered ancestor or section -> / |
| /serve-team-university/restore-leaders/ | sitemap | / | no recovered ancestor or section -> / |
| /serve/ | sitemap, google | / | no recovered ancestor or section -> / |
| /share-your-story/ | sitemap | / | no recovered ancestor or section -> / |
| /single-mom-widow-story/ | sitemap | / | no recovered ancestor or section -> / |
| /special-hosting/ | sitemap | / | no recovered ancestor or section -> / |
| /staff-updates/ | sitemap | /about/our-staff/ | staff -> /about/our-staff/ |
| /stock-transfer-donations/ | sitemap | / | no recovered ancestor or section -> / |
| /stu/small-group/leader/ | sitemap | / | no recovered ancestor or section -> / |
| /students-playback/ | sitemap | / | no recovered ancestor or section -> / |
| /summer-events/ | sitemap | / | no recovered ancestor or section -> / |
| /summer-splash-social-feed/ | sitemap | / | no recovered ancestor or section -> / |
| /thank-you-for-registering/ | sitemap | / | no recovered ancestor or section -> / |
| /thank-you-freedom-weekend/ | sitemap | / | no recovered ancestor or section -> / |
| /thank-you-small-groups-leader-training/ | sitemap | / | no recovered ancestor or section -> / |
| /thank-you/ | sitemap | / | no recovered ancestor or section -> / |
| /unite714/ | sitemap | / | no recovered ancestor or section -> / |
| /united-guide-onl/ | sitemap | / | no recovered ancestor or section -> / |
| /united-series/ | sitemap | / | no recovered ancestor or section -> / |
| /unitedserve/ | sitemap | / | no recovered ancestor or section -> / |
| /water-baptism-class-sign-up-mckinney/ | sitemap | / | no recovered ancestor or section -> / |
| /water-baptism-information/ | sitemap | / | no recovered ancestor or section -> / |
| /who-we-are-video/ | sitemap | / | no recovered ancestor or section -> / |
