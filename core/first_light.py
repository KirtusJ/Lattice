"""A fictional opening night. One decision changes after the print proof."""
from .document import blank
from .workspace import apply


def sample():
    steps = [dict(op="create", id="room", title="Gallery booking", kind="Source",
                  body="The library has reserved the east gallery for Friday at 6 pm.",
                  author="Inez", facts={"Start": "18:00", "Room": "East gallery"})]

    def card(key, title, owner, status, text, *inputs):
        steps.append(dict(op="create", id=key, kind="Work item", role="Active",
                          title=title, body=text, author=owner, facts=dict(status=status, owner=owner),
                          links=[dict(to=k, type="uses", propagate=False) for k in inputs]))

    card("proof", "Check the invitation", "Mira", "In review",
         "The proof says Friday at 6 pm. Compare the booking with the printed time before signing off.", "room")
    card("send", "Send invitations", "Jules", "To do",
         "Send the approved invitation to the library list. Ask for access needs in the reply.", "proof")
    card("walk", "Walk the visitor route", "Inez", "To do",
         "Start at the street entrance. Check that each turn has a sign and mark any gaps.")
    card("credits", "Confirm artist credits", "Inez", "Done",
         "All six photographers confirmed spelling and display order.")
    card("labels", "Print wall labels", "Tao", "In progress",
         "Match each photographer to the credit sheet. Print one large type copy for the desk.", "credits")
    card("audio", "Record audio guide", "Mira", "In progress",
         "Read each caption aloud in display order. Leave a pause between photographs.")
    card("frames", "Hang the prints", "Tao", "Done",
         "Six prints are up. The large landscape faces the entrance.")
    steps += [dict(op="lock", name="Print proof"),
              dict(op="revise", id="room", author="Inez",
                   body="The library moved our start to 7 pm. The gallery and date are unchanged.",
                   facts={"Start": "19:00", "Room": "East gallery"}),
              dict(op="create", id="timing", title="Disagree · Invitation time", kind="Assessment",
                   author="Jules", body="The proof still says 6 pm. Change it to 7 pm before mailing.",
                   links=[dict(to="proof", type="reviews", version=1, propagate=False)],
                   components=[dict(type="lattice/review/v1", subject="proof", version=1, outcome="Disagree")])]
    stamps = iter(f"2026-06-08T10:{minute:02d}:00Z" for minute in range(len(steps)))
    return apply(blank("First Light"), steps, 0, stamps.__next__)[0]
