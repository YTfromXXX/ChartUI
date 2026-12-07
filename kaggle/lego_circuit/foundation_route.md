# Approaching a protocol foundation: route and story (draft)

Written for the author's team. We are **not** affiliated with the Litecoin Foundation, and nothing here
should say or imply that we are, or that we hold access, a role or approval from them.

## Two corrections first

- BCH does not need data "from 1 byte up to 32 bytes". 32 MB is its block size limit; 32 bytes is a typical hash size. Different units. Do not put the sentence in a paper.
- The "key" in this plan is a **signing key for authorship** (σ2 Ed25519): it proves who wrote a paper. It opens no door. Access to a foundation comes from its public channels and from the quality of the work.

## Best route (in order)

1. **Make the work checkable.** A short paper, a reproducible toy model, a test suite. Label the 6-byte circuit as a fictional teaching model, not chain data.
2. **Sign it.** `sign_document` in `parts.py` signs the paper's SHA-256. Publish the public key and the signature next to the paper; people can verify it offline.
3. **Split by kind.**
   - *Ideas and explanations* (this LEGO / animation material): post to the public research or community channels, or propose it through the project's public improvement-proposal process.
   - *Any suspected vulnerability*: **report privately first** through the security contact in the project's own security policy, give them time to fix it, and publish nothing (no animation, no thread) before they agree. Never test on mainnet or against other people's funds.
4. **Find the official channels yourselves.** Take the foundation's contact and the security policy only from its official website and its official code repository; do not trust a contact copied from a chat, a screenshot or this file. I have not verified any address.
5. **Ask for something small.** "Would you read a 2-page note?" beats "give us access". Offer to answer questions in public.
6. **Keep a log.** Dates of messages, versions sent, signatures, replies.

## What not to do

- No claims of endorsement, partnership or insider access.
- No use of the foundation's name or logo in our branding.
- No unverified incident or technical claims (see README section 5).
- No private data of other people in the paper or the animation.

## Free animation: "The Route"

`foundation_route.html` is a self-contained canvas animation (open it in a browser): LEGO parts
carry a signed note along six stops (Draft, Sign, Check, Public channel, Private security channel, Reply).
A frame goes dark in the hidden stage, matching "secrecy is fog, not a made-up number".
It is a teaching illustration only.
