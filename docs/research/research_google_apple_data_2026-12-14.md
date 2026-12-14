# Topic 5 — The Google and Apple data ecosystems (Mark 3 literature research, 2026-12-14)

> Part of the [Mark 3 research depository](README.md). Facts gathered by two Sonnet 5.5 readers (a
> first pass and a verification pass against official pages); synthesis and design reading by
> Opus 5.5. **These facts have a short half-life** — pages are dated where they showed a date;
> re-check before building against them.
> Bears on: decisions 29–30 (intake and onboarding: the staged import, the two tracks, one-way
> sync with approved write-back).

## What the evidence says (verified against official pages unless marked)

1. **Reading Gmail at all needs a restricted scope — even headers only.** `gmail.metadata` sits in
   the same Restricted class as `gmail.readonly`; `gmail.send` is only Sensitive. Verified on
   Google's Gmail scopes page.
2. **A restricted scope whose data is stored or sent through a server needs an annual security
   assessment.** The assessment is CASA, run by a third-party lab at an assurance level Google
   assigns, repeated at least every 12 months (verified). Google publishes no price.
   Community-reported prices run about $500–$4,500 a year (2026 reports: "minimum $675").
   Google says review takes "several weeks". Price and duration are unverified.
3. **Without verification, an app using sensitive or restricted scopes is capped at 100 new users
   over the project's lifetime**, and the cap "cannot be reset or changed" (verified). In
   "Testing" status, authorisations expire seven days after consent (verified).
4. **Contacts (People API) and Calendar are believed Sensitive, not Restricted.** This is
   unverified on an official page; only a third-party guide says so. Sensitive scopes need app
   verification but no annual assessment.
5. **Google's Data Portability API is not an import route for core data.** It covers 29
   countries (EU, Switzerland, UK). Its 15 resource groups include no Gmail, Contacts or Calendar
   (verified).
6. **Apple has no documented server route to contacts or calendars.**
   1. iCloud Mail works over IMAP with an app-specific password (verified, Apple page). Apple's
      app-specific password page names mail, contacts and calendars.
   2. The CalDAV and CardDAV server addresses appear only in third-party sources, and one Apple
      developer-forum thread reports a fresh app-specific password failing on contacts.
   3. On the device: since iOS 17, calendar access is write-only or full; write-only cannot read
      any existing event (verified, WWDC23). Since iOS 18, users can share selected contacts only
      (verified). Health data stays on the device unless sync is on.
   4. Apple's privacy export (privacy.apple.com) gives contacts, calendars and mail as .vcf, .ics
      and .eml files to download within 14 days (verified, Sept 2026). A user can upload them.
7. **Phone platform is not account provider.**
   1. Statcounter, November 2026: iOS has 56.7% of US smartphones and 51.4% in the UK; Android
      leads in wider Europe at 62.7%.
   2. Email-open share (Litmus) is dominated by Apple Mail because of how opens are counted, and
      swings month to month. It is not account share.
   3. Gmail is the largest account provider by third-party estimates. Many iPhone users hold
      Google accounts.
8. **Microsoft is a real third account type, and the easiest to integrate.** Delegated `Mail.Read`,
   `Contacts.Read` and `Calendars.Read` need no admin consent for personal accounts (verified,
   Graph permissions reference).
9. **Incremental sync and write-back are well supported on Google.**
   1. Sync tokens exist for Gmail, Calendar and People; an expired token means a full resync.
   2. Quota is not a constraint.
   3. Contact write-back needs the etag and a field mask, takes several minutes to show up, and
      should be done one write at a time per user.
   4. Google's own guidance is to ask for scopes in context (incremental authorisation), and
      users can untick scopes.

## What it means for Mark 3

1. **Decision 30's fast pass at sign-up (contacts, calendar, recent mail headers): changed.**
   1. **Mail headers cannot be part of a cheap sign-up tier for public users.** Headers carry the
      same restricted-scope gate as bodies — an annual third-party assessment, with a named cost
      of roughly $500–$4,500 a year and weeks of review — or the lifetime 100-user cap without it.
   2. Recommended tiers:
      - **Sign-up:** contacts and calendar (sensitive scopes: app verification, no annual
        assessment). The first conversation opens from those.
      - **Mail:** a later tier, offered once the user is on board. It goes live for the public
        only after the assessment is passed.
      - **Friends-and-family alpha:** fits under the 100-user lifetime cap as an unverified app
        in production status. Testing status is unsuitable, because the seven-day expiry breaks
        background sync.
   3. The assessment is a **fixed annual cost, not a per-user one**, so it is a new line in the
      cost budget. It is a cost to name now, before the import is built (Costs: Run).
      **Mike's decision** — see the summary.
2. **Decision 29's "two tracks most users arrive on" (Google and Apple): changed to per account,
   not per phone.**
   1. **Google** is the main route: server APIs, incremental sync, write-back.
   2. **Apple** has no documented server route for contacts or calendar. The options are an
      on-device iOS app (contacts with the iOS 18 limit; calendar needs full access to read), a
      user-uploaded privacy export (.vcf, .ics), or IMAP mail with an app-specific password.
      Each is friction. Recommended: for Apple-account users, contacts and calendar come through
      a future iOS app or an export upload, with IMAP optional. **Pending a technical spike**
      before the plan commits.
   3. **Microsoft** is a cheap third route worth keeping in view.
3. **Decision 30's sync model (one way in, a private layer, approved write-back of plain facts
   field by field): confirmed for Google.** Etag-guarded, field-masked contact updates are exactly
   what the API supports. The design must expect a propagation delay of minutes and must not
   confirm a write by reading it straight back. On Apple, write-back is unproven server-side.
4. **Decision 30's "each deeper tier with its own consent": confirmed.** It is Google's own
   recommended pattern, and the design must handle partial grants (users can untick scopes).

## Questions to put to an expert

1. What does a CASA assessment cost and take for a small server-side app reading Gmail metadata,
   and which assurance level is likely? (a lab, or a developer who has been through it)
2. Is CalDAV/CardDAV with app-specific passwords against iCloud reliable enough to build on in
   2027, or is an iOS app the only dependable route? (iOS developer)
3. Under GDPR / UK GDPR, does importing a user's contacts create duties toward those contacts (the
   third parties) that shape what may be stored? (data-protection lawyer)

## Reader's evidence notes (verbatim from the reader, 2026-12-14)

*The reader's own notes, kept whole so no detail is lost in synthesis. Where they and the sections above differ, the sections above are the considered reading; where a second-pass verification corrected a figure, the correction is noted above.*

### Key findings

1. Gmail scope classes: gmail.metadata, gmail.readonly, gmail.modify, gmail.compose, gmail.insert, gmail.settings.basic, mail.google.com are RESTRICTED. gmail.send is SENSITIVE. gmail.labels non-sensitive. So the "headers only" scope (gmail.metadata) is NOT a cheaper tier in review terms: it is restricted like full bodies. - developers.google.com/gmail/api/auth/scopes - page date none - confidence high (read).
2. Restricted-scope apps that access data from/through a server need the CASA security assessment by a Google-empanelled assessor; reverification and assessment at least every 12 months; brand verification first (domain, public home page, privacy policy meeting Limited Use); demo video of consent flow; justify why narrower scopes will not work; "can potentially take several weeks". - restricted-scope-verification page - no date - high (read).
3. CASA tiers: Google's page says apps are assigned AL1 or AL2 by user count, scopes etc.; an AL2 app stays AL2; level can rise with growth; Google's Trust and Safety contacts you. Cost is not on any Google page. - support.google.com/cloud/answer/13465431 - no date - high (read).
4. CASA price (third-party, not Google): a lab (TAC Security) lists Tier 2 at about $540 (Basic) to $720 (Premium), Tier 3 $3,600; an undated 2024-era comparison blog gives $800-1,200 for Tier 2 and $5,000-8,000 for Tier 3, turnaround ~1-3 weeks. A self-scan Tier 2 is free but not validated. A CASA must be submitted within 30 days of initiation. - search results only (switchlabs.dev, tacsecurity.com, appdefensealliance.dev) - low-medium confidence; prices conflict; get quotes.
5. Unverified apps with sensitive/restricted scopes: lifetime cap of 100 new users, cannot be reset; when exhausted Google sign-in is disabled for new users; users see the "unverified app" warning screen. - support.google.com/cloud/answer/7454865 and /15549945 as summarised in a search result - search result only - medium-high.
6. Testing mode: up to 100 listed test users; authorizations by test users expire after 7 days (refresh token 7-day expiry), except apps requesting only name/email/profile/openid. - search result summarising support pages, plus OAuth2 doc fetch confirming the 7-day rule for external apps in Testing status - high (read for the 7 days; search-only for the 100 test-user count).
7. Refresh tokens: 100 per Google Account per OAuth client ID (oldest silently invalidated); unused 6 months expires; password change revokes tokens when Gmail scopes included; user revocation. - developers.google.com/identity/protocols/oauth2 - no date - high (read).
8. People API scopes: contacts (read/write), contacts.readonly, contacts.other.readonly, plus user.birthday.read, user.addresses.read, user.phonenumbers.read, user.emails.read etc. Calendar: many scopes incl. calendar.readonly, calendar.events, calendar.events.readonly, calendar.freebusy. Tasks: tasks, tasks.readonly. Drive: drive, drive.file, drive.readonly, drive.metadata.readonly. The scopes page did not mark sensitivity per scope in the fetched text; from memory (UNVERIFIED here): contacts, calendar, drive.readonly, tasks are sensitive; drive (full) and drive.readonly are restricted. - oauth2/scopes - no date - sensitivity classification NOT confirmed by fetched text; verify on each API's auth page.
9. Gmail sync: history.list with startHistoryId; history typically kept at least a week, sometimes less; out of range gives 404 and a full sync is needed; push (Pub/Sub watch) can trigger partial syncs. Quotas: 1,200,000 units/min/project, 6,000 units/min/user; messages.get 20 units (60 for full/raw), history.list 2, watch 100; note about updated usage quotas dated May 1, 2026. - developers.google.com/gmail/api/guides/sync and /reference/quota - read - high. (Watch must be renewed at least every 7 days - from memory, not confirmed in fetch.)
10. Calendar sync: syncToken incremental; deletes included; 410 Gone means clear store and full resync; params must match. - calendar sync guide - read - high. Push (watch channels) not covered in fetched text.
11. People API sync: connections.list requestSyncToken=true, syncToken afterwards, 410 means full resync (page does NOT state a 7-day expiry; I believe it is 7 days but unconfirmed). Writes: updateContact needs the etag (person.metadata.sources.etag) and updatePersonFields; only contact-based persons editable; writes "may have a propagation delay of several minutes for sync requests"; syncs "not intended for read-after-write"; mutate requests for one user should be sequential. - developers.google.com/people/v1/contacts - no date - high (read).
12. Data Portability API: lets third parties export user data from Google products; supports one-time or time-based access of 30 or 180 days, with exports every 24 hours until consent expires; aimed at EEA users (policy page text per search result); availability depends on user location (a Google support article lists countries - I could not reach it); not for accounts under 18; needs app verification, demo video and security assessment where required. Resource groups listed in scopes: Chrome, Maps, My Activity, Play, Search, Shopping, YouTube, Nest, etc. I saw NO Gmail, Contacts or Calendar groups in the scopes page text (about 70 dataportability.* scopes), so it does not appear to cover the core data this design needs. - developers.google.com/data-portability pages (read) plus search results - date none - medium-high. Time-based access is the only "recurring" mechanism.
13. Google Takeout (manual archive export; MBOX/vCard/ICS) was not researched (no source fetched); from memory only - UNVERIFIED.
14. Incremental authorization: Google recommends requesting scopes in context (include_granted_scopes=true); granular permissions let users tick some and not others, so the app must check granted scopes and degrade; warning: include_granted_scopes adds earlier scopes to the request, which can show an unverified-app warning if not all are approved. Google says a small initial scope list "tends to improve consent rates" - qualitative claim only, no grant-rate figure found. - developers.google.com/identity/protocols/oauth2/web-server - read (first 100k chars) - high for the guidance, no evidence on rates.
15. Apple iCloud Mail: IMAP imap.mail.me.com port 993 SSL; app-specific password needed for third-party clients; SMTP with the same password; no POP. - support.apple.com/en-us/102525 - published Feb 3, 2026 - read - high.
16. iCloud CalDAV/CardDAV with app-specific passwords: NOT confirmed by any page I read (the page above does not mention either). From memory (UNVERIFIED): iCloud exposes CalDAV/CardDAV at caldav.icloud.com / contacts.icloud.com with app-specific passwords; there is no public iCloud REST API. Apple's "Sign in with Apple" gives a stable per-app user id, optional name and email (possibly a private relay address) - from memory, not fetched.
17. Apple on-device (NOT READ - tool returned titles only; content below is the tool's recollection and my own prior knowledge): EventKit iOS 17+ splits calendar access into write-only (create events, cannot read) and full access (requestFullAccessToEvents; Info.plist keys NSCalendarsFullAccessUsageDescription / NSCalendarsWriteOnlyAccessUsageDescription); iOS 18 Contacts has a limited authorization (user picks contacts; ContactAccessButton / contact access picker); HealthKit is per-data-type, the app is not told whether read was denied, data unavailable when device locked, and data is not accessible from a server - only from the device. Verify on developer.apple.com.
18. Apple privacy data export (privacy.apple.com): NOT researched (support page fetch returned an unrelated article; search budget exhausted). From memory (UNVERIFIED): user-initiated request, delivered in days to weeks, contacts as vCard, calendars as ICS, much else CSV/JSON; not an API, no recurring access.
19. Microsoft Graph: Calendars.ReadWrite delegated does not need admin consent (permissions reference, page metadata updated 2026-12-03). Mail.Read and Contacts.ReadWrite not seen (page truncated); from memory delegated, no admin consent for personal accounts. Delta queries exist for sync (from memory). - learn.microsoft.com/en-us/graph/permissions-reference - read first 100k of 620k chars - medium.
20. Health Connect: landing page read: Android SDK 28+, background reading supported, CRUD plus change-sync functions, medical-records FHIR support, Jetpack library 1.1.0 stable. It is an on-device API (from memory, not confirmed in the fetched text): no server access, per-data-type permissions, background-read and history-read permissions. - developer.android.com/health-and-fitness/guides/health-connect - no date (newsletter references May 2025) - medium.
21. Mobile OS share, Statcounter, month shown as November 2026 (page range to 2026-12-13): US iOS 56.7% / Android 43.27%; UK iOS 51.43% / Android 48.56%; Europe (continent, includes Russia/Turkey etc.) Android 62.71% / iOS 37.27%. - gs.statcounter.com - read - medium-high (JavaScript chart did not render; headline figures only). Note: Statcounter measures web traffic, not installed base.
22. Email provider share (Gmail/iCloud/Outlook) and calendar usage: NOT obtained.

### Access table

| Data kind | Google route | Apple route | Gate / cost / limit |
|---|---|---|---|
| Contacts (read) | People API, contacts.readonly or contacts scope; sync tokens | iCloud CardDAV with app-specific password (unconfirmed here); on-device Contacts framework (iOS 18 limited option) | Google: sensitive scope - verification (not CASA, per my recollection, unconfirmed), 100-user cap while unverified. Apple server route: user must create app-specific password (2FA required) |
| Calendar (read) | Calendar API; syncToken, push channels | iCloud CalDAV (unconfirmed); EventKit full access on device | Google sensitive scope. iOS 17 write-only vs full access |
| Mail headers | gmail.metadata (RESTRICTED) | iCloud IMAP imap.mail.me.com:993, app-specific password | Google: restricted = CASA yearly (about $540-1,800 lab fees reported + engineering), weeks of review |
| Mail bodies | gmail.readonly (RESTRICTED) | IMAP | same as above; Gmail quota 6,000 units/min/user, messages.get 20-60 units |
| Drive | drive.readonly / drive.file / drive.metadata.readonly | iCloud Drive: no third-party server API found | drive.file is narrow (app-created/opened files); broad read is restricted (unverified recollection) |
| Tasks | Tasks API tasks / tasks.readonly | Reminders via EventKit on device or CalDAV VTODO (unconfirmed) | Google tasks likely sensitive (unverified) |
| Health | Health Connect (on-device, Android) | HealthKit (on-device only, not server) | Needs the phone app to relay; permissions per data type |
| Bulk export | Data Portability API (EEA-focused; 30/180-day time-based access; no mail/contacts/calendar groups seen); Takeout manual | privacy.apple.com manual request | Data Portability still needs verification and assessment |
| Write-back contacts | People API updateContact (etag, updatePersonFields, sequential) | CardDAV PUT with ETag/If-Match (from memory); CNContactStore save on device | needs full contacts scope, not readonly |
| Write-back events | Calendar API events (calendar.events scope) | CalDAV PUT; EventKit | |
| Microsoft | Graph delegated Mail.Read, Contacts.ReadWrite, Calendars.ReadWrite; user consent suffices (Calendars confirmed) | n/a | Azure app registration; publisher verification (from memory) |

### The reader's reading against the design (letters refer to the assumptions in its brief; superseded by "What it means for Mark 3")

A. Two tracks, Google or Apple: complicates. Phone OS is split (US iOS 56.7%, UK 51.4%, wider Europe Android 62.7%, Statcounter Nov 2026), but mobile OS is not email or calendar provider: an iPhone user may well use Gmail, and Outlook/Microsoft is a real third account type. I found no email-provider share data. Treat "track" as per-account (Google account, iCloud account, Microsoft/other IMAP), not per-phone.

B. Staged import by value and cost: complicates. Google's costs do not tier the way the design assumes: headers (gmail.metadata) are restricted just like bodies, so the CASA/verification gate applies at the first mail request, not at the bodies stage. Contacts and calendar (sensitive) are cheaper to clear than any mail. Staged consent itself is endorsed by Google (incremental authorization, granular permissions) but you must handle users unticking scopes and the warning issue with include_granted_scopes. Quota is not a constraint for headers: history.list 2 units, messages.get 20 units against 6,000 units/min/user.

C. One-way sync in plus field-level write-back: mostly supports, with pitfalls. Google offers sync tokens (410 means full resync), history API (404 means full resync, retention at least a week), and updateContact with etag and field mask, which fits field-by-field write-back well. Pitfalls documented: writes take several minutes to appear in sync, so do not read your own write for confirmation; mutates per user should be sequential; need full contacts scope (not readonly), which raises the review bar. Apple CalDAV/CardDAV etag behaviour was not verified.

D. Server plus Android phone app: supports for Google, complicates for Apple. A server can reach Google APIs with tokens, and iCloud only through IMAP/CalDAV/CardDAV with user-made app-specific passwords (friction, no OAuth). Apple's on-device frameworks and HealthKit need an iOS app; an Android-only app gives no route to those, so Apple-account users would depend on app-specific passwords. Health Connect fits an Android app but is read on-device.

Also: the Google "under 100 users unverified" path exists but is a lifetime cap of 100 new users (not concurrent), cannot be reset; Testing mode with up to 100 listed test users forces re-consent every 7 days, which breaks background sync. So a small pilot is workable only with a short horizon or the verification route.

### The reader's questions for an expert

1. Exact current CASA tier (AL1 vs AL2) and total real cost/time for a small server-side app requesting gmail.readonly or gmail.metadata, including labs' fees and engineering effort.
2. Whether contacts, calendar and drive scopes are sensitive-only (no CASA) and which drive scopes are restricted.
3. Whether a server can use iCloud CalDAV/CardDAV today with app-specific passwords, discovery URLs, ETag/If-Match semantics, and whether Apple has restricted this.
4. Whether Data Portability API covers Gmail/Contacts/Calendar, and the full country list (EEA only?).
5. Current Gmail email-provider share and calendar usage in US/UK.
6. Grant-rate evidence for incremental authorization.
7. Calendar push (watch) channel lifetimes and Gmail watch renewal period.

## Second-pass verification (2026-12-14)

### Verification table

| # | Item | Verdict | Source | Page date | Quote / note |
|---|---|---|---|---|---|
| 1 | Unverified-app cap: 100 new users, lifetime, no reset | CONFIRMED | support.google.com/cloud/answer/15549945 (Manage App Audience); also 7454865 | none shown (c) 2026 | "The user cap applies over the entire lifetime of the project, and it cannot be reset or changed." 7454865: "100 new users in total, after the app presents the unverified app screen." Cap is per project, only for unapproved sensitive/restricted scopes (search summary of same page family; FAQ 13463817 says exhaustion can disable sign-in). |
| 2 | Testing status: authorisations expire after 7 days | CONFIRMED | support.google.com/cloud/answer/15549945 | none shown | "Authorizations by a test user will expire seven days from the time of consent." Search summary says the page also says an offline refresh token expires too; the fetch returned only the first sentence. Testing also caps at 100 listed test users. |
| 3a | gmail.metadata restricted | CONFIRMED | developers.google.com/workspace/gmail/api/auth/scopes | none shown | Table: gmail.metadata = Restricted ("View your email message metadata such as labels and headers, but not the email body"); gmail.readonly = Restricted. |
| 3b | gmail.send sensitive only | CONFIRMED | same | none shown | gmail.send = Sensitive ("Send email on your behalf"). Also restricted: gmail.compose, insert, modify, settings.basic, mail.google.com. Sensitive: addons.current.message.* |
| 3c | Contacts / Calendar sensitive, not restricted | UNVERIFIED on an official page; supported by third-party | Google scope list and Calendar auth page carry no labels; Nylas guide (third party) lists calendar.readonly and contacts.readonly as sensitive, verification only | n/a | The official scopes page gave scope names only (contacts, contacts.readonly, contacts.other.readonly, directory.readonly; calendar.*). Console shows the label. |
| 4 | Restricted scopes + server storage need annual security assessment | CONFIRMED (tier/price partly) | support.google.com/cloud/answer/13465431; developers.google.com/identity/protocols/oauth2/production-readiness/restricted-scope-verification | none shown | "applications requesting access to restricted scopes must undergo an annual security assessment." "If you store or transmit restricted scope data on servers, then you need to complete a security assessment." Reassess "at least every 12 months after your assessor's Letter of Assessment (LOA) approval date." Google's page says apps are assigned AL1 or AL2 (risk-based, by user count and scopes), not "Tier 2"; framework is CASA (App Defense Alliance). AL2 stays AL2. Assessor is a third-party authorised lab; Google does not name one or set price on these pages. Restricted review "can potentially take several weeks." |
| 4b | CASA price and duration | UNVERIFIED (community only) | search summary: $500-$4,500 "per Google docs" (not found on the two Google pages I fetched); forum: TAC Security discounted Tier 2 at $540/yr (2024); a 2026 post "minimum $675"; Tier 2 assessment 2-3 weeks | n/a | Treat as estimates. Self-scan Tier 2 reported withdrawn (forum quoting Google). CASA Accelerator lets existing SOC 2/ISO 27001/HITRUST reduce checks. |
| 5 | Google Data Portability API | CORRECTED | support.google.com/accounts/answer/14452558; developers.google.com/data-portability/user-guide/scopes | none shown | Not EEA-only: 29 countries listed = EU members incl. Switzerland and UK. Not available outside that list; Google Takeout is the fallback. API refuses under-18 accounts. Resource groups: 15 groups (alerts, businessmessaging, chrome, discover, fitbit, maps, mymaps, myactivity, order_reserve, play, saved, search_ugc, searchnotifications, shopping, streetview, youtube). NO Gmail, Contacts or Calendar group. Help page lists Chrome, Maps, Play, Search, Shopping, YouTube. GA 6 March 2024 (release notes via search). |
| 6a | iCloud Mail by IMAP + app-specific password | CONFIRMED | support.apple.com/en-us/102525 | n/a | imap.mail.me.com:993 SSL; smtp.mail.me.com:587; POP not supported. App-specific password for the incoming server. |
| 6b | App-specific passwords reach mail, contacts, calendars | CONFIRMED (general), servers UNVERIFIED on Apple page | support.apple.com/en-us/102654 | 8 Oct 2025 | "allow you to sign in to your Apple Account in apps made by developers other than Apple"; third-party apps may need access "like mail, contacts, and calendars". Page also says for supported apps you may "authorize the app using your Apple Account" instead. |
| 6c | CalDAV/CardDAV server addresses | UNVERIFIED on an Apple page | third party only: caldav.icloud.com (443), contacts.icloud.com (vdirsyncer docs, Nylas, DAVx5) | n/a | Apple support page 102525 does not mention CalDAV/CardDAV. Apple Developer Forums thread 845152 (recent): fresh app-specific password returns 401 from contacts.icloud.com, unanswered. Reports: password reset revokes all app-specific passwords; max 25. |
| 7a | iOS 17 calendar access levels | CONFIRMED | WWDC23 session 10052 | 2023 | "three levels of access... No access, write-only access, or full access." Write-only: "cannot read any existing events... including events added by the same app." Full: "fetch or modify existing events, access existing calendars". APIs requestWriteOnlyAccessToEvents / requestFullAccessToEvents; "Full access prompts will be denied more often". Info.plist keys NSCalendarsWriteOnlyAccessUsageDescription / NSCalendarsFullAccessUsageDescription (missing string crashes). |
| 7b | iOS 18 limited contacts access | CONFIRMED | WWDC24 session 10121 (via search summary); ContactAccessButton docs | 2024 | User can share only selected contacts; app sees `.limited` status; ContactAccessButton / contactAccessPicker add contacts to the set. Under limited access app can also create/modify contacts. |
| 7c | HealthKit: on device, no server API | PARTLY CONFIRMED | apple.com/legal/privacy/data/en/health-app/ | n/a | "Data stays on the device unless you enable sync or backup"; iCloud copy end-to-end encrypted with 2FA ("Apple will not be able to read your health and activity data synced to iCloud"); apps "must request the ability to read data". The developer page did not render, so "no server REST API" rests on general knowledge, UNVERIFIED. |
| 8 | privacy.apple.com copy contents / formats | CONFIRMED | support.apple.com/102208 | Published 11 Sep 2026 | "Data that you store with iCloud such as contacts, calendars, notes, bookmarks, reminders"; "Contacts, calendars, bookmarks, and mail are provided in formats such as .vcf, .ics, .html, and .eml." Ready data: 14 days to download. EU/UK/Japan users can schedule one-time or recurring downloads (daily for 30 days / weekly for 180 days) for certain data. One request per Apple Account. |
| 9 | Email share | CONFIRMED as opens, not accounts | litmus.com/email-client-market-share | Oct 2026 data | Measures opens (1.7bn+ opens), not accounts: Apple 75.84%, Gmail 17.02%, Outlook desktop 3.49%, Yahoo 2.25%, Outlook.com 0.31%. Apple figure inflated by Mail Privacy Protection. Earlier Litmus July 2026 per Oberlo: Apple 62.26 / Gmail 27.3 / Outlook 5.83, so the numbers swing by month. Account-count estimates (third-party, not official; SellCell/clean.email): Gmail about 1.8bn users, iCloud Mail about 950m (ecosystem-based, doubtful), Outlook about 400m, Yahoo about 225m. |
| 10 | Microsoft Graph delegated Mail.Read, Contacts.Read, Calendars.Read | CONFIRMED: no admin consent, personal accounts supported | learn.microsoft.com/en-us/graph/permissions-reference | none shown | Each row "AdminConsentRequired | Yes | No" (application | delegated). Each: "The *Mail.Read* [Contacts.Read / Calendars.Read] delegated permission is available for consent in personal Microsoft accounts." Caveat: Microsoft overview says tenant app-consent policies can still restrict user consent for work/school accounts. |

### New facts that matter

1. Google Data Portability cannot serve a Gmail/Contacts/Calendar import: no such resource groups exist, and it is limited to 29 European countries. Not a route.
2. Because gmail.metadata is restricted, even a headers-only Gmail read puts a server-side app into the annual assessment. Only gmail.send and (per third parties) contacts/calendar read avoid it. Contacts + Calendar read are verification-only (3-5 business days per Google via search summary).
3. The 100-user cap is project-lifetime and unresettable; used up by testers, it cannot be recovered. Testing status gives 100 test users but 7-day expiry, so a personal-use Testing app needs re-consent weekly.
4. Google's page says AL1/AL2, not "Tier 2"; price is not published by Google on pages I read.
5. Apple has an Account Data Transfer API (EU, UK, Japan; Account Holder application, mainly App Store data; categories at privacy.apple.com/file-guides/transfer/accountdata, did not render). Not shown to cover contacts/calendars/mail.
6. iCloud imports: IMAP is documented officially; CalDAV/CardDAV is only third-party documented and has a live unanswered 401 report. Fallback: privacy.apple.com export gives .vcf/.ics/.eml files the user uploads (Apple page dated Sep 2026).
7. Microsoft is the easy path: all three delegated scopes need no admin consent and work for personal accounts.
8. Contacts: iOS 18 limited access means an on-device import may see only a subset; calendar full access is a separate, more-denied prompt.

### Sources

| Citation | Link | read/search-only | date | takeaway |
|---|---|---|---|---|
| Manage App Audience | https://support.google.com/cloud/answer/15549945 | read | n/a (2026 footer) | lifetime cap; 7-day test authorisation |
| Unverified apps | https://support.google.com/cloud/answer/7454865 | read | n/a | 100 new users in total |
| Gmail scopes | https://developers.google.com/workspace/gmail/api/auth/scopes | read | n/a | metadata/readonly restricted; send sensitive |
| OAuth scopes list | https://developers.google.com/identity/protocols/oauth2/scopes | read (partial) | n/a | contacts/calendar scope names, no labels |
| Security Assessment | https://support.google.com/cloud/answer/13465431 | read | n/a | annual; AL1/AL2; LOA |
| Restricted scope verification | https://developers.google.com/identity/protocols/oauth2/production-readiness/restricted-scope-verification | read | n/a | server storage triggers; 12 months; several weeks |
| Data Portability scopes | https://developers.google.com/data-portability/user-guide/scopes | read | n/a | 15 groups, none mail/contacts/calendar |
| Share a copy of data | https://support.google.com/accounts/answer/14452558 | read | n/a | 29 countries |
| Nylas Google verification guide | https://developer.nylas.com/docs/provider-guides/google/google-verification-security-assessment-guide/ | search-only | n/a | third-party sensitive/restricted table, CASA cost anecdotes |
| iCloud Mail settings | https://support.apple.com/en-us/102525 | read | n/a | IMAP/SMTP hosts |
| App-specific passwords | https://support.apple.com/en-us/102654 | read | 8 Oct 2025 | mail/contacts/calendars apps |
| vdirsyncer iCloud tutorial | https://sources.debian.org/src/vdirsyncer/0.19.3-5/docs/tutorials/icloud.rst | search-only | n/a | caldav/contacts.icloud.com |
| Apple forums 401 thread | https://developer.apple.com/forums/thread/845152 | search-only | recent | CardDAV 401 with fresh password |
| WWDC23 10052 | https://developer.apple.com/videos/play/wwdc2023/10052/ | read | 2023 | EventKit levels |
| WWDC24 10121 | https://developer.apple.com/videos/play/wwdc2024/10121 | search-only | 2024 | limited contacts |
| Get a copy of data | https://support.apple.com/102208 | read | 11 Sep 2026 | vcf/ics/eml |
| Account Data Transfer API | https://developer.apple.com/support/account-data-transfer-api | read | n/a | EU/UK/Japan |
| Health privacy | https://www.apple.com/legal/privacy/data/en/health-app/ | read | n/a | on-device, E2E iCloud |
| Litmus share | https://www.litmus.com/email-client-market-share | read | Oct 2026 | opens, Apple 75.84 |
| SellCell providers | https://sellcell.com/blog/most-popular-email-provider-by-number-of-users | search-only | 2026 | account estimates |
| Graph permissions reference | https://learn.microsoft.com/en-us/graph/permissions-reference | read (3 slices) | n/a | no admin consent; personal OK |

## Sources

| Citation | Link | Read / search-only | Page date | Takeaway |
|---|---|---|---|---|
| Restricted scope verification | https://developers.google.com/identity/protocols/oauth2/production-readiness/restricted-scope-verification | read | none | CASA needed for server access; annual; several weeks |
| Security Assessment (CASA) | https://support.google.com/cloud/answer/13465431 | read | none (c 2026) | AL1/AL2, annual LOV, no cost stated |
| OAuth scopes list | https://developers.google.com/identity/protocols/oauth2/scopes | read | none | scope names; sensitivity not shown |
| Gmail API scopes | https://developers.google.com/gmail/api/auth/scopes | read | none | metadata/readonly restricted |
| OAuth 2.0 overview | https://developers.google.com/identity/protocols/oauth2 | read | none | 7-day testing expiry; 100 token limit |
| Web server OAuth flow | https://developers.google.com/identity/protocols/oauth2/web-server | read (partial) | none | incremental auth, granular consent |
| Unverified apps / Manage App Audience | https://support.google.com/cloud/answer/7454865 ; https://support.google.com/cloud/answer/15549945 | search result only | none | 100 new-user lifetime cap |
| Gmail sync guide | https://developers.google.com/gmail/api/guides/sync | read | none | history 404, at least a week |
| Gmail quota | https://developers.google.com/gmail/api/reference/quota | read | note dated May 1, 2026 | 6,000 units/min/user |
| Calendar sync guide | https://developers.google.com/workspace/calendar/api/guides/sync | read | none | syncToken, 410 |
| People API contacts | https://developers.google.com/people/v1/contacts | read | none | etag, propagation delay |
| Data Portability overview/policy/time-based | https://developers.google.com/data-portability | read / search | none | 30/180-day access, EEA-aimed |
| CASA price (TAC Security, switchlabs) | https://tacsecurity.com/?p=16767 ; https://switchlabs.dev/post/casa-tier-2-tier-3-security-review-providers-pricing-and-the-cheapest-option | search result only | 2024-era | $540-1,800 Tier 2 range |
| Apple iCloud Mail IMAP settings | https://support.apple.com/en-us/102525 | read | Feb 3, 2026 | imap.mail.me.com:993, app-specific password |
| Statcounter mobile OS US / UK / Europe | https://gs.statcounter.com/os-market-share/mobile/united-states-of-america (and -united-kingdom, /europe) | read | Nov 2026 | see finding 21 |
| Health Connect guide | https://developer.android.com/health-and-fitness/guides/health-connect | read (landing) | none | SDK 28+, background read |
| Microsoft Graph permissions reference | https://learn.microsoft.com/en-us/graph/permissions-reference | read (first 100k chars) | updated 2026-12-03 | Calendars.ReadWrite no admin consent |
| Apple EventKit / Contacts / HealthKit docs | developer.apple.com/documentation/... | NOT effectively read (JS-rendered) | n/a | details in finding 17 unverified |



Sources wanted but not reachable: [sources_wanted_not_accessible_2026-12-14.md](sources_wanted_not_accessible_2026-12-14.md).


