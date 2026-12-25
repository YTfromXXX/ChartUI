package core

import (
	"crypto/ed25519"
	"encoding/base64"
	"strings"
)

const (
	// SigmaPrefix starts every signature string: s2:<public key b64url>:<signature b64url>.
	SigmaPrefix = "s2"
	// PaperDomain and HandoverDomain separate what a signature means; they are part of the signed bytes.
	PaperDomain    = "genesis-mesh/paper/1\n"
	HandoverDomain = "genesis-mesh/handover/1\n"
)

var b64 = base64.RawURLEncoding

// PaperDigest is sha256(domain + text) as lowercase hex.
func PaperDigest(text string) string { return SHA256Hex(PaperDomain + text) }

// parse splits "s2:<pub>:<sig>" and decodes both parts (32-byte key, 64-byte signature).
func parse(s string) (ed25519.PublicKey, []byte, string, bool) {
	p := strings.Split(s, ":")
	if len(p) != 3 || p[0] != SigmaPrefix {
		return nil, nil, "", false
	}
	pub, e1 := b64.DecodeString(p[1])
	sig, e2 := b64.DecodeString(p[2])
	if e1 != nil || e2 != nil || len(pub) != ed25519.PublicKeySize || len(sig) != ed25519.SignatureSize {
		return nil, nil, "", false
	}
	return ed25519.PublicKey(pub), sig, p[1], true
}

// DistinctValidSigners counts distinct public keys whose signature over the paper text verifies.
func DistinctValidSigners(text string, sigs []string) int {
	msg := []byte(PaperDomain + PaperDigest(text))
	seen := map[string]bool{}
	for _, s := range sigs {
		pub, sig, id, ok := parse(s)
		if ok && ed25519.Verify(pub, msg, sig) {
			seen[id] = true
		}
	}
	return len(seen)
}

// PaperStatus is "dual_signed" with two or more distinct valid signers, otherwise "draft".
func PaperStatus(text string, sigs []string) string {
	if DistinctValidSigners(text, sigs) >= 2 {
		return "dual_signed"
	}
	return "draft"
}

// HandoverBody is the canonical body both holders sign (after HandoverDomain).
func HandoverBody(role, fromPub, toPub, note string) (string, error) {
	return Canon(map[string]any{"role": role, "from": fromPub, "to": toPub, "note": note})
}

// VerifyHandover accepts only if from != to, sigOld verifies under the from key and sigNew under the to key, both over the same message.
func VerifyHandover(role, fromPub, toPub, note, sigOld, sigNew string) bool {
	if fromPub == toPub {
		return false
	}
	body, err := HandoverBody(role, fromPub, toPub, note)
	if err != nil {
		return false
	}
	msg := []byte(HandoverDomain + body)
	check := func(s, want string) bool {
		pub, sig, id, ok := parse(s)
		return ok && id == want && ed25519.Verify(pub, msg, sig)
	}
	return check(sigOld, fromPub) && check(sigNew, toPub)
}
