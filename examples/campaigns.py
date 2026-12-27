"""Build a campaign end to end: create, add sequence steps, start, inspect.

Note: ``start()`` actually begins sending mail, so run against a test org.
"""

from __future__ import annotations

from warmbly import Warmbly


def main() -> None:
    client = Warmbly()

    campaign = client.campaigns.create(
        name="Q3 outreach",
        description="Follow-up sequence for inbound leads",
        stop_on_reply=True,
        open_tracking=True,
        link_tracking=True,
        daily_limit=200,
    )
    print("campaign:", campaign.id)

    # Steps are created blank and then filled in: POST takes no body, so the
    # server owns ordering and you never have to renumber anything.
    first = client.campaigns.create_step(campaign.id)
    client.campaigns.update_step(
        campaign.id,
        first.id,
        subject="Quick question about {{.Company}}",
        body_html="<p>Hi {{.FirstName}}, ...</p>",
        wait_after=3,  # days to wait before the next step fires
    )

    second = client.campaigns.create_step(campaign.id)
    client.campaigns.update_step(
        campaign.id,
        second.id,
        subject="Re: Quick question",
        body_html="<p>Just following up ...</p>",
    )
    print("steps:", [s.id for s in client.campaigns.list_steps(campaign.id)])

    # Pick a mailbox to send from and attach it to the campaign.
    account = next(iter(client.emails.list(limit=1)))
    client.campaigns.set_senders(
        campaign.id, senders=[{"email_account_id": account.id, "weight": 1}]
    )

    # Preview the merge tags against a sample contact. No side effects.
    preview = client.campaigns.preview_template(
        subject="Quick question about {{.Company}}",
        body_html="<p>Hi {{.FirstName}}, ...</p>",
    )
    print("preview subject:", preview.subject, "unresolved:", preview.unresolved)

    # Send yourself a real preview, then check the campaign is launch-ready.
    client.campaigns.send_test_email(
        campaign.id, account_id=account.id, recipient="you@example.com"
    )
    report = client.campaigns.preflight(campaign.id)
    print("preflight ready:", report.ready, "errors:", report.errors)

    # See how the mailbox's day would be split if this campaign had priority.
    # Nothing is saved: pass the same settings to update() to keep them.
    capacity = client.campaigns.sender_capacity(
        campaign_id=campaign.id, priority="high"
    )
    for sender in capacity.senders:
        for share in sender.campaigns:
            print(
                f"{sender.email} / {share.name}: {share.expected_today} today"
                f" (was {share.previous_expected_today})"
            )

    # Launch it, then read the activity log.
    client.campaigns.start(campaign.id)
    print("started")
    for entry in client.campaigns.logs(campaign.id, limit=20):
        print("  log:", entry.event_type, entry.message)

    # Pause it again.
    client.campaigns.stop(campaign.id)
    print("stopped")

    client.close()


if __name__ == "__main__":
    main()
