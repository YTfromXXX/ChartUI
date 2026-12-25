package core

import (
	"encoding/json"
	"fmt"
)

// Genesis is the "prev" of the first line of a luna-6 history.
const Genesis = "0000000000000000000000000000000000000000000000000000000000000000"

// ChainResult mirrors the Python verify(): OK, line count, index of the first bad line (-1 if none), reason, head hash.
type ChainResult struct {
	OK       bool
	Count    int
	BadIndex int
	Reason   string
	Head     string
}

// LineHash is sha256 of the canonical JSON of the line without its "hash" field.
func LineHash(line map[string]any) (string, error) {
	body := make(map[string]any, len(line))
	for k, v := range line {
		if k != "hash" {
			body[k] = v
		}
	}
	c, err := Canon(body)
	if err != nil {
		return "", err
	}
	return SHA256Hex(c), nil
}

// VerifyChain checks JSONL lines: valid JSON object, seq counts from 0, prev links, text/hash fields agree, hash is right,
// and each line is in canonical form. It detects edits, deletions, reordering, truncation of the middle and forged lines.
// It cannot detect a rewrite of the whole file: record Head outside the file (or sign it) for that.
func VerifyChain(lines []string) ChainResult {
	prev := Genesis
	for i, raw := range lines {
		bad := func(why string) ChainResult { return ChainResult{false, len(lines), i, why, prev} }
		dec := json.NewDecoder(stringsReader(raw))
		dec.UseNumber()
		var m map[string]any
		if err := dec.Decode(&m); err != nil {
			return bad("not a JSON object")
		}
		for k, v := range m { // json.Number -> int64 so Canon can print it
			if n, ok := v.(json.Number); ok {
				iv, err := n.Int64()
				if err != nil {
					return bad("non-integer number")
				}
				m[k] = iv
			}
		}
		if seq, ok := m["seq"].(int64); !ok || seq != int64(i) {
			return bad("seq out of order")
		}
		if p, _ := m["prev"].(string); p != prev {
			return bad("prev does not match the previous line")
		}
		if q, ok := m["query"].(string); ok && SHA256Hex(q) != m["query_sha256"] {
			return bad("query text does not match its hash")
		}
		if a, ok := m["answer"].(string); ok && SHA256Hex(a) != m["answer_sha256"] {
			return bad("answer text does not match its hash")
		}
		want, err := LineHash(m)
		if err != nil {
			return bad(fmt.Sprint("cannot canonicalise: ", err))
		}
		if h, _ := m["hash"].(string); h != want {
			return bad("hash mismatch")
		}
		if c, _ := Canon(m); c != raw {
			return bad("line is not in canonical form")
		}
		prev = want
	}
	return ChainResult{true, len(lines), -1, "", prev}
}
