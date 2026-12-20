"""Search LinkedIn for leads, add the new ones to a campaign, and reply to a conversation.

Reading needs ``READ_SOCIAL`` and changing anything ``MANAGE_SOCIAL``. The
member behind the key needs ``view_contacts`` to search, ``manage_contacts`` to
import, ``manage_campaigns`` to pick a campaign's social senders and
``access_unibox`` for conversations. The workspace needs a connected LinkedIn
account or a linked GraphKit workspace.

Set ``WARMBLY_CAMPAIGN_ID`` and ``LINKEDIN_SEARCH_URL`` (a LinkedIn or Sales
Navigator search address) before running it.
"""

from __future__ import annotations

import os

from warmbly import ConflictError, Warmbly


def main() -> None:
    client = Warmbly(api_key=os.environ["WARMBLY_API_KEY"])
    campaign_id = os.environ["WARMBLY_CAMPAIGN_ID"]

    status = client.social.status()
    if not status.available:
        raise SystemExit("social accounts are not available on this instance")

    linkedin = [a for a in client.social.list_accounts() if a.channel == "linkedin"]
    if not linkedin:
        raise SystemExit("connect a LinkedIn account first")
    account = linkedin[0]
    print("searching from", account.display_name, f"({account.status})")

    # Turn a search built on LinkedIn into a query, then read one page.
    query = client.social.parse_url(url=os.environ["LINKEDIN_SEARCH_URL"]).query
    if not query:
        raise SystemExit("LinkedIn did not recognise that search address")
    try:
        page = client.social.search(query=query, account_id=account.id, limit=25)
    except ConflictError as exc:
        # search_limit_reached, licence_required, stale_cursor, account_unavailable
        raise SystemExit(f"search refused: {exc.code}: {exc.message}") from exc
    if page.usage is not None:
        print(f"searches left today: {page.usage.remaining}")

    # Only people Warmbly has not reached yet.
    fresh = [
        hit.key
        for hit in page.data
        if hit.key and (hit.warmbly is None or hit.warmbly.outreach == "none")
    ]
    print(f"{len(fresh)} of {len(page.data)} results are new")
    if not fresh:
        return

    # Import them and look up a work email for each one in the background.
    started = client.social.import_leads(
        query=query,
        keys=fresh,
        account_id=account.id,
        campaign_ids=[campaign_id],
        find_emails=True,
    )
    if started.import_id:
        job = client.social.retrieve_import(started.import_id)
        print("import", job.status, f"{job.processed}/{job.total}")

    # Let the campaign's social steps run from this account. The set call
    # replaces the whole list, so only fill an empty one here; changing a list
    # someone else may be editing is a separate, deliberate step.
    senders = client.campaigns.social_accounts(campaign_id)
    if not senders.account_ids:
        client.campaigns.set_social_accounts(campaign_id, account_ids=[account.id])
    elif account.id not in senders.account_ids:
        print("campaign already has social senders:", senders.account_ids)

    # Answer the oldest unread LinkedIn conversation.
    for conversation in client.social.list_conversations(
        account_id=account.id, unread=True
    ):
        print("unread:", conversation.last_message_preview)
        client.social.send_message(conversation.id, body="Thanks, I will follow up.")
        client.social.mark_read(conversation.id)
        break


if __name__ == "__main__":
    main()
