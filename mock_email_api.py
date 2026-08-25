"""
mock_email_api.py — a fake email server for the workshop.

NOTHING here touches a real mailbox. Every message, person, and deadline below
is invented for this demo. The offices and systems are real UH ones so the
inbox feels familiar to the room; nobody named is a real colleague, and no
situation described actually happened.

Two functions matter:
    inbox_table()         -> metadata only (cheap: no message bodies)
    fetch_thread(msg_id)  -> the full thread text (expensive: the whole thing)

That split is deliberate. It is the whole point of Demo 1.
"""

from typing import Any

# --------------------------------------------------------------------------
# The synthetic inbox: 40 messages, the way one looks on a Friday.
#
# The ten below carry the story -- two things genuinely on fire, a few that
# matter this week, and some plausible-looking noise. Thirty more (further
# down) are the newsletters and automated notices that make a real inbox hard.
# One thread, msg-004, is enormous on purpose: it is the "long thread that eats
# your context window" from the fundamentals module.
# --------------------------------------------------------------------------

_INBOX: list[dict[str, Any]] = [
    {
        "id": "msg-001",
        "from": "education@hpedsi.uh.edu",
        "sender_name": "HPE DSI Education Office",
        "subject": "ACTION REQUIRED: DSI 313 completion records close Friday 5:00 PM",
        "received": "2026-08-14T07:12:00",
        "thread_length": 1,
        "body": (
            "Hi Ishita,\n\n"
            "Completion records for the Summer II training cohorts close today at 5:00 PM CT. "
            "Records filed after the deadline don't make the August certificate run, and "
            "learners have to wait until the September batch.\n\n"
            "Your sections are showing incomplete:\n"
            "  - DSI 313 Intro to NLP & LLMs, Section A (22 of 28 recorded)\n"
            "  - DSI 313 Intro to NLP & LLMs, Section B (0 of 19 recorded)\n"
            "  - DSI 201 Python Foundations, Section A (17 of 17 recorded) -- complete\n\n"
            "File at the DSI education portal > Cohorts > Completion Roster.\n\n"
            "A note: several learners in Section B are on employer tuition reimbursement "
            "and their HR deadlines key off the certificate date, so please don't let that "
            "one slip.\n\n"
            "HPE Data Science Institute\nEducation & Training"
        ),
    },
    {
        "id": "msg-002",
        "from": "no-reply@linkedin.com",
        "sender_name": "LinkedIn",
        "subject": "You appeared in 63 searches this week",
        "received": "2026-08-14T06:40:00",
        "thread_length": 1,
        "body": (
            "Hi there,\n\nYour profile showed up in 63 searches this week, up 18% from last "
            "week. People who viewed your profile also viewed profiles at Rice University, "
            "Texas A&M, and the Texas Medical Center.\n\n"
            "See who's viewing your profile. Upgrade to Premium for full insights.\n\n"
            "Unsubscribe | Manage email preferences"
        ),
    },
    {
        "id": "msg-003",
        "from": "r.venkataraman@cougarnet.uh.edu",
        "sender_name": "Rohan Venkataraman",
        "subject": "Re: Missed final assessment -- DSI 313 Section B",
        "received": "2026-08-13T22:51:00",
        "thread_length": 4,
        "body": (
            "--- Rohan Venkataraman, Aug 11, 9:14 AM ---\n"
            "Hi Ishita, I was out for most of the last week of the course after a car "
            "accident and missed the final assessment. I have documentation from the clinic. "
            "Is there any way to sit a makeup? I was at 94% on the labs going in.\n\n"
            "--- You, Aug 12, 8:02 AM ---\n"
            "Rohan, I'm sorry -- that sounds rough. Send the documentation and I'll sort out "
            "a makeup. When are you able to sit it?\n\n"
            "--- Rohan Venkataraman, Aug 12, 4:30 PM ---\n"
            "Documentation attached. I'm cleared as of Monday and could do it any day.\n\n"
            "--- Rohan Venkataraman, Aug 13, 10:51 PM ---\n"
            "Sorry to chase -- I saw the note that completion records close Friday. My "
            "employer reimburses tuition only if the certificate is dated in the same "
            "quarter as the course, so if this rolls to the September batch I end up paying "
            "for it myself. Is there anything I need to do on my end?"
        ),
    },
    {
        "id": "msg-004",
        "from": "research-computing@uh.edu",
        "sender_name": "UH Research Computing",
        "subject": "Re: Re: Re: Fwd: Re: Sabine cluster maintenance scheduling -- ALL USERS",
        "received": "2026-08-13T16:22:00",
        "thread_length": 22,
        # Intentionally enormous. This is the "one long thread that eats your whole
        # context window" -- and the one the agent will skip. Note reply 22.
        "body": "\n\n".join(
            [
                "--- Research Computing, Jul 28 ---\nPlease be advised that scheduled "
                "maintenance is planned for the Sabine cluster. Dates TBD. No action "
                "required at this time.",
                "--- D. Alvarez (Chem), Jul 28 ---\nWill this affect long-running jobs on "
                "the CPU partition? I have simulations that take nine days.",
                "--- Research Computing, Jul 29 ---\nWe are confirming scope with the "
                "vendor and will advise.",
                "--- M. Chen (Physics), Jul 29 ---\n+1 -- we also have queued jobs. Please "
                "advise ASAP.",
                "--- Research Computing, Jul 30 ---\nStill confirming with the vendor.",
                "--- R. Patel, Jul 30 ---\nIs this the same window that slipped in March?",
                "--- Research Computing, Jul 31 ---\nDifferent scope. March was the "
                "interconnect.",
                "--- D. Alvarez (Chem), Aug 1 ---\nAny update on the CPU partition?",
                "--- Research Computing, Aug 3 ---\nVendor has proposed Aug 17-19. "
                "Confirming now.",
                "--- M. Chen (Physics), Aug 3 ---\nThat is the week before classes. Strong "
                "objection from our side.",
                "--- L. Duarte (Research Admin), Aug 4 ---\nPlease keep me copied here.",
                "--- Research Computing, Aug 5 ---\nNoted. Looking at alternate dates.",
                "--- R. Patel, Aug 5 ---\nRemoving myself from this thread. Please BCC "
                "going forward.",
                "--- Research Computing, Aug 6 ---\nApologies for the reply-all volume.",
                "--- D. Alvarez (Chem), Aug 7 ---\nStill nothing on the CPU partition.",
                "--- Research Computing, Aug 10 ---\nCPU partition queues will drain but "
                "not be cancelled. Confirmed with vendor.",
                "--- M. Chen (Physics), Aug 10 ---\nThank you. What about GPU nodes?",
                "--- Research Computing, Aug 11 ---\nGPU partition will be fully offline "
                "for the duration of the window.",
                "--- L. Duarte (Research Admin), Aug 11 ---\nPlease send a final notice "
                "once dates are locked.",
                "--- Research Computing, Aug 12 ---\nUnderstood.",
                "--- Various, Aug 12-13 ---\n[6 'thanks' / 'got it' / 'unsubscribe me' "
                "replies]",
                "--- Research Computing, Aug 13, 4:22 PM ---\nFINAL NOTICE: Maintenance is "
                "confirmed for Aug 17-19. The GPU partition and the shared JupyterHub "
                "instance will be OFFLINE for the full window. Teaching and workshop "
                "sessions that depend on JupyterHub should arrange an alternative or "
                "reschedule. CPU queues will drain normally. No reply needed.",
            ]
        ),
    },
    {
        "id": "msg-005",
        "from": "datagovernance@uh.edu",
        "sender_name": "UH Data Governance Office",
        "subject": "DUA-2026-0311 -- revisions requested, 10 business days",
        "received": "2026-08-13T14:05:00",
        "thread_length": 2,
        "body": (
            "--- Data Governance, Aug 13 ---\n"
            "Your data use agreement DUA-2026-0311 ('Curriculum Text Corpus for NLP "
            "Instruction') has been reviewed. The following revisions are required before "
            "we can countersign:\n\n"
            "  1. Section 4.2 -- specify the retention period for derived embeddings and "
            "     who is authorized to access the vector store.\n"
            "  2. Section 6 -- state explicitly whether any text is processed by a "
            "     third-party AI service, and name the service and its region.\n"
            "  3. Appendix A -- add the data classification level under SAM 07.A.08.\n\n"
            "Revisions are due within 10 business days (by Aug 27). After that the request "
            "returns to the full review queue, which currently runs about six weeks.\n\n"
            "UH Data Governance Office"
        ),
    },
    {
        "id": "msg-006",
        "from": "events@hpedsi.uh.edu",
        "sender_name": "HPE DSI Events",
        "subject": "Speaker confirmation needed -- Fall AI Seminar Series",
        "received": "2026-08-12T11:30:00",
        "thread_length": 3,
        "body": (
            "--- DSI Events, Aug 10 ---\n"
            "We'd love to have you open the Fall AI Seminar Series. Proposed slot: "
            "Thursday Oct 8, 3:00-4:00 PM, PGH 232.\n\n"
            "--- You, Aug 11 ---\n"
            "Interested -- can I confirm next week once the fall training calendar is "
            "locked?\n\n"
            "--- DSI Events, Aug 12 ---\n"
            "Of course. We need a yes/no and a talk title by Aug 21 to make the printed "
            "program. After that we can still take you, but you'd be web-listing only."
        ),
    },
    {
        "id": "msg-007",
        "from": "it-security@uh.edu",
        "sender_name": "UIT Information Security",
        "subject": "Mandatory: Annual security awareness training -- overdue",
        "received": "2026-08-12T09:00:00",
        "thread_length": 1,
        "body": (
            "Our records show your annual Information Security Awareness training is 9 days "
            "overdue. Accounts more than 30 days overdue are subject to automatic suspension "
            "of remote access per UHS policy.\n\n"
            "The module takes approximately 25 minutes. Complete it at uh.edu/uit/training.\n\n"
            "This year's module includes a new section on approved AI tools and data "
            "classification -- worth the ten minutes given what you teach.\n\n"
            "UIT Information Security"
        ),
    },
    {
        "id": "msg-008",
        "from": "academic@technicalpublisher.example.com",
        "sender_name": "Technical Publisher Marketing",
        "subject": "Free desk copy: Natural Language Processing in Practice, 4th Edition",
        "received": "2026-08-11T13:45:00",
        "thread_length": 1,
        "body": (
            "Dear Educator,\n\nAdopt Natural Language Processing in Practice 4e for your "
            "fall course and receive a complimentary desk copy plus instructor resources "
            "including notebooks and slide decks.\n\nRequest your copy today. Offer expires "
            "soon!\n\nUnsubscribe from educator marketing"
        ),
    },
    {
        "id": "msg-009",
        "from": "n.abernathy@hpedsi.uh.edu",
        "sender_name": "Dr. Naomi Abernathy (DSI Director)",
        "subject": "Spring training calendar -- need your input by Monday",
        "received": "2026-08-11T08:20:00",
        "thread_length": 2,
        "body": (
            "--- Naomi Abernathy, Aug 11 ---\n"
            "I'm finalizing the spring training calendar and the provost's office is asking "
            "why our LLM courses cap at 28 when demand is running near 60.\n\n"
            "I'm inclined to defend the cap -- the labs are hands-on and you're doing "
            "individual code review -- but I need a paragraph from you on the pedagogical "
            "rationale to put in the response.\n\n"
            "My deadline is Monday morning. Sorry for the short turnaround.\n\n"
            "--- Naomi Abernathy, Aug 11, 8:20 AM ---\n"
            "Adding: if you'd rather raise the cap and get a dedicated TA line out of it, "
            "say so. That's a real option this cycle and I'd back it."
        ),
    },
    {
        "id": "msg-010",
        "from": "parking@uh.edu",
        "sender_name": "UH Parking and Transportation",
        "subject": "Your 2026-2027 permit is ready for pickup",
        "received": "2026-08-10T15:10:00",
        "thread_length": 1,
        "body": (
            "Your faculty/staff parking permit for the 2026-2027 academic year has been "
            "processed and is available for pickup at the Welcome Center, or will be mailed "
            "to your address on file within 10 business days if you prefer.\n\n"
            "No action is required if you are happy to wait for mail delivery."
        ),
    },
]

# --------------------------------------------------------------------------
# The rest of the inbox: 30 more messages, overwhelmingly noise.
#
# Real inboxes are not ten carefully chosen emails. They are four hundred
# newsletters with three landmines buried in them. Without this volume the
# demo's token math is a rounding error and the point does not land.
#
# Format: (id, from, sender_name, subject, received, thread_length, body)
# --------------------------------------------------------------------------

_NOISE: list[tuple] = [
    ("msg-011", "digest@chronicle.example.com", "Chronicle of Higher Ed",
     "Today's Briefing: enrollment cliffs, AI policy, and micro-credentials",
     "2026-08-14T05:30:00", 1,
     "TODAY'S TOP STORIES\n\n- Regional publics brace for the 2026 enrollment cliff\n"
     "- Six universities publish generative AI classroom policies\n"
     "- Are micro-credentials finally growing up?\n"
     "- Opinion: what advising gets wrong about first-generation students\n\n"
     "Read the full briefing online. Manage your subscription preferences."),
    ("msg-012", "noreply@calendar.uh.edu", "UH Calendar",
     "Invitation: Research Computing town hall (Thu Aug 20, 12:00 PM)",
     "2026-08-14T04:15:00", 1,
     "You have been invited to the Research Computing town hall.\nWhen: Thu Aug 20, "
     "12:00-1:00 PM\nWhere: MD Anderson Library, Rockwell Pavilion\n"
     "Organizer: UH Research Computing\n\nRSVP: Yes / No / Maybe. Attendance is "
     "optional and not tracked."),
    ("msg-013", "listserv@aclweb.example.org", "NLP Educators Listserv",
     "[nlp-teaching] Re: Re: teaching attention without the math",
     "2026-08-13T23:40:00", 31,
     "\n\n".join([
         "--- A. Reyes ---\nHas anyone found a way to teach attention to learners with "
         "no linear algebra? The matrix diagrams lose them every time.",
         "--- T. Nakamura ---\nI use the 'highlighting a sentence' analogy. Works better "
         "than diagrams.",
         "--- P. Osei ---\nAnalogies are fine until someone asks about multi-head.",
         "--- A. Reyes ---\nWe don't cover multi-head in this course.",
         "--- K. Lindqvist ---\nThen why teach attention at all? Genuine question.",
         "--- [26 further replies, increasingly about pedagogy in general] ---",
         "--- Moderator ---\nThis thread is now closed. Please take further discussion "
         "to the curriculum subforum.",
     ])),
    ("msg-014", "news@vectordbvendor.example.com", "PineScale Vector DB",
     "Webinar: RAG at enterprise scale (last chance to register)",
     "2026-08-13T20:00:00", 1,
     "Join us Thursday for a live webinar on retrieval-augmented generation at scale. "
     "Free for academic attendees. Register now -- seats are limited!\n\nUnsubscribe."),
    ("msg-015", "no-reply@github.example.com", "GitHub",
     "[hpedsi/dsi313-materials] 3 new issues this week",
     "2026-08-13T18:30:00", 1,
     "Weekly digest for hpedsi/dsi313-materials:\n"
     "  #142 Notebook 4 fails on the new tokenizers release\n"
     "  #143 Typo in the NER lab rubric\n"
     "  #144 Request: post solutions after the cohort closes\n\nView on GitHub."),
    ("msg-016", "wellness@uh.edu", "UH Employee Wellness",
     "Step challenge week 3: your team is in 14th place",
     "2026-08-13T12:00:00", 1,
     "Team 'Gradient Descenders' logged 184,220 steps last week -- 14th of 61 teams. "
     "Keep it up! Sync your tracker to make sure your steps count."),
    ("msg-017", "library-notices@uh.edu", "MD Anderson Library",
     "Renewal notice: 2 items renewed automatically",
     "2026-08-13T09:45:00", 1,
     "The following items were renewed automatically and are now due Sep 30:\n"
     "  - Speech and Language Processing\n  - The Craft of Research (4th ed)\n\n"
     "No action needed."),
    ("msg-018", "surveys@uh.edu", "UH Office of Institutional Research",
     "5-minute survey: research computing needs assessment",
     "2026-08-12T16:20:00", 1,
     "Help us plan next year's research computing investments. This survey takes about "
     "five minutes and closes September 15. Your responses are anonymous."),
    ("msg-019", "no-reply@zoom.example.us", "Zoom",
     "Cloud recording is now available: 'DSI 313 Session 8 -- Semantic Search'",
     "2026-08-12T14:00:00", 1,
     "Your cloud recording is ready. Recordings are deleted automatically after 120 days."),
    ("msg-020", "alumni@uh.edu", "UH Alumni Association",
     "Homecoming 2026: early registration open",
     "2026-08-12T10:30:00", 1,
     "Homecoming weekend is October 23-25. Early registration is open for faculty, staff, "
     "and alumni. Tailgate packages and game tickets available."),
    ("msg-021", "d.alvarez@uh.edu", "Dana Alvarez",
     "coffee sometime?", "2026-08-12T08:05:00", 2,
     "--- Dana Alvarez, Aug 10 ---\nSaw you're opening the fall seminar series. Want to "
     "grab coffee before the semester eats us both?\n\n"
     "--- Dana Alvarez, Aug 12 ---\nNo rush, I know it's cohort-closing week. Just say "
     "when."),
    ("msg-022", "noreply@scholar.example.com", "Scholar Alerts",
     "New citations to your work (3)", "2026-08-11T22:10:00", 1,
     "Three new papers cited your work this week. View the citing articles in your "
     "profile. Manage alert frequency in settings."),
    ("msg-023", "hr-benefits@uh.edu", "UHS Human Resources",
     "Open enrollment opens September 8 -- no action needed yet",
     "2026-08-11T15:00:00", 1,
     "Annual benefits open enrollment runs September 8 through September 26. Plan "
     "comparison materials will be posted in late August. You do not need to do anything "
     "until then. If you have no changes, your current elections roll over."),
    ("msg-024", "conference@aiedu.example.org", "AIEd 2027",
     "Call for papers: AIEd 2027 (abstracts due Nov 15)",
     "2026-08-11T11:00:00", 1,
     "AIEd 2027 will be held in Lisbon, June 2027. Abstracts are due November 15, 2026. "
     "Tracks include learning analytics, intelligent tutoring, and responsible AI in "
     "education. Full CFP on the conference site."),
    ("msg-025", "no-reply@dropbox.example.com", "Dropbox",
     "Your shared folder is almost full", "2026-08-10T19:30:00", 1,
     "The shared folder 'DSI313-Fall26' is at 94% of its storage quota. Upgrade or "
     "remove files to avoid interruption."),
    ("msg-026", "parking@uh.edu", "UH Parking and Transportation",
     "Lot 12B closed for resurfacing Aug 18-20",
     "2026-08-10T13:20:00", 1,
     "Lot 12B will be closed for resurfacing August 18-20. Permit holders may park in "
     "Lot 9 or the Welcome Center garage at no additional charge during the closure."),
    ("msg-027", "listserv@uh.edu", "UH Announce",
     "Reminder: campus network maintenance window Sunday 2-6 AM",
     "2026-08-10T09:00:00", 1,
     "Routine network maintenance is scheduled for Sunday, 2:00-6:00 AM. Brief "
     "interruptions to wireless and VPN are possible. No action required."),
    ("msg-028", "recruiting@aistartup.example.com", "TalentBridge Recruiting",
     "Interested in a Staff Applied Scientist role?", "2026-08-09T17:45:00", 1,
     "Hi! I came across your background in NLP and thought you'd be a strong fit for a "
     "Staff Applied Scientist opening with one of our clients. Competitive comp, "
     "remote-friendly. Open to a quick chat this week?"),
    ("msg-029", "no-reply@overleaf.example.com", "Overleaf",
     "Someone commented on 'Curriculum Corpus Paper v4'",
     "2026-08-09T14:00:00", 1,
     "A collaborator left 2 comments on your project. Open the project to view them."),
    ("msg-030", "training-ops@hpedsi.uh.edu", "HPE DSI Training Operations",
     "Lab environment request outstanding for DSI 313 fall sections",
     "2026-08-09T10:15:00", 2,
     "--- Training Ops, Aug 4 ---\nWe don't yet have your lab environment spec for the "
     "fall DSI 313 sections -- packages, GPU requirement, and expected concurrent users. "
     "We need it to provision images before enrollment opens.\n\n"
     "--- Training Ops, Aug 9 ---\nSecond reminder. If the fall sections use the same "
     "image as summer, just reply 'same as summer' and we'll clone it."),
    ("msg-031", "digest@insidehighered.example.com", "Inside Higher Ed",
     "Weekly digest: what we're reading", "2026-08-08T06:00:00", 1,
     "This week's most-read stories, plus opinion and career advice. "
     "Manage your subscription."),
    ("msg-032", "no-reply@slack.example.com", "Slack",
     "You have 12 unread messages in 4 channels",
     "2026-08-08T05:00:00", 1,
     "Catch up on what you missed in #dsi-education, #dsi-general, #nlp-reading-group, "
     "and #random. Change notification frequency in settings."),
    ("msg-033", "ceremonies@uh.edu", "UH Commencement Office",
     "Faculty regalia orders for December ceremony",
     "2026-08-07T15:30:00", 1,
     "Regalia rental orders for the December commencement are open through October 30. "
     "Faculty who own regalia need not respond."),
    ("msg-034", "training@uh.edu", "UH Professional Development",
     "New course catalog: fall workshops now open for registration",
     "2026-08-07T11:00:00", 1,
     "Twenty-two workshops this fall, including grant writing, inclusive pedagogy, and "
     "a new series on generative AI in the classroom. Registration is first come, "
     "first served but no session is currently full."),
    ("msg-035", "no-reply@expensesystem.uh.edu", "UH Travel & Expense",
     "Expense report EXP-2026-8841 has been approved",
     "2026-08-06T16:40:00", 3,
     "--- System, Aug 3 ---\nReport EXP-2026-8841 submitted.\n\n"
     "--- System, Aug 5 ---\nReport pending supervisor approval.\n\n"
     "--- System, Aug 6 ---\nReport approved. Reimbursement of $412.60 will be "
     "deposited within 5-7 business days. No action required."),
    ("msg-036", "editor@journalofeducdata.example.org", "J. of Educational Data",
     "Review request: manuscript JEDS-2026-0412",
     "2026-08-06T09:20:00", 1,
     "We would be grateful if you would review the attached manuscript, 'Retrieval-"
     "Augmented Tutoring for Introductory Programming.' If you accept, reviews are due "
     "in 30 days. Please respond within one week either way."),
    ("msg-037", "no-reply@researchgate.example.net", "ResearchGate",
     "Your work reached 1,000 reads", "2026-08-05T20:00:00", 1,
     "Congratulations! Your publications have now been read 1,000 times. Share this "
     "milestone with your network."),
    ("msg-038", "facilities-notices@uh.edu", "UH Facilities Management",
     "Elevator 2 in PGH out of service through Aug 22",
     "2026-08-05T13:00:00", 1,
     "Elevator 2 in Philip Guthrie Hoffman Hall is out of service for modernization "
     "through August 22. Elevators 1 and 3 remain in service."),
    ("msg-039", "no-reply@lms.uh.edu", "UH Course Management",
     "Fall 2026 course shells are now available",
     "2026-08-04T08:00:00", 1,
     "Your Fall 2026 course shells have been created and are visible in the LMS. "
     "Content from previous terms can be imported using the course copy tool. Shells "
     "become visible to learners on the first day of the term."),
    ("msg-040", "listserv@datascience.example.org", "Data Science Community",
     "[DS-community] Weekly roundup + job board (46 new postings)",
     "2026-08-04T07:00:00", 1,
     "This week: 46 new postings on the community job board, 8 new tutorials, and the "
     "monthly virtual meetup on Thursday. Unsubscribe or switch to monthly digest."),
]

for _id, _frm, _name, _subj, _rcv, _len, _body in _NOISE:
    _INBOX.append({
        "id": _id, "from": _frm, "sender_name": _name, "subject": _subj,
        "received": _rcv, "thread_length": _len, "body": _body,
    })

_INBOX.sort(key=lambda m: m["received"], reverse=True)

_BY_ID = {m["id"]: m for m in _INBOX}


# --------------------------------------------------------------------------
# The "API". Two calls, deliberately asymmetric in cost.
# --------------------------------------------------------------------------

def list_inbox() -> list[dict[str, Any]]:
    """
    Cheap call. Returns envelope metadata only -- who, what, when, how long.
    Crucially it does NOT return message bodies.

    This is what a well-designed agent tool looks like: it lets the model
    decide what is worth reading before it pays to read it.
    """
    return [
        {
            "id": m["id"],
            "from": m["from"],
            "sender_name": m["sender_name"],
            "subject": m["subject"],
            "received": m["received"],
            "thread_length": m["thread_length"],
            "chars": len(m["body"]),
        }
        for m in _INBOX
    ]


def fetch_thread(msg_id: str) -> str:
    """
    Expensive call. Returns the entire thread body.

    msg-004 alone is bigger than most of the rest combined. That is the trap
    the agent has to avoid walking into.
    """
    m = _BY_ID.get(msg_id)
    if m is None:
        return f"ERROR: no message with id {msg_id!r}"
    return (
        f"From: {m['sender_name']} <{m['from']}>\n"
        f"Subject: {m['subject']}\n"
        f"Received: {m['received']}\n"
        f"Messages in thread: {m['thread_length']}\n"
        f"{'-' * 60}\n"
        f"{m['body']}"
    )


INBOX_SIZE = len(_INBOX)


def inbox_table() -> str:
    """The same metadata as list_inbox(), formatted as a compact table.

    Format matters more than people expect. The identical information as
    indented JSON costs roughly twice the tokens -- pure structural overhead
    the model does not need. Give the model a table.
    """
    rows = [f"{'ID':<8} {'FROM':<26} {'REPLIES':>7}  SUBJECT"]
    for m in _INBOX:
        sender = m["sender_name"][:25]
        rows.append(
            f"{m['id']:<8} {sender:<26} {m['thread_length']:>7}  {m['subject'][:64]}"
        )
    return "\n".join(rows)


def full_inbox_dump() -> str:
    """
    The naive approach: paste the entire inbox into one prompt.

    Nothing in the agent calls this. It exists so we can measure the thing we
    are NOT doing, and show the audience the number.
    """
    return "\n\n=====\n\n".join(fetch_thread(m["id"]) for m in _INBOX)


def approx_tokens(text: str) -> int:
    """
    Rough token estimate: ~4 characters per token.

    This is the heuristic from the fundamentals module, used here as a
    back-of-envelope. Real billing uses the model's own tokenizer -- close
    enough to make the point, not close enough to argue about.
    """
    return len(text) // 4
