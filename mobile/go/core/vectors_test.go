package core

import (
	"encoding/json"
	"os"
	"testing"
)

type vectors struct {
	Luna6 struct {
		Entries []struct {
			Entry    map[string]any `json:"entry"`
			Canon    string         `json:"canonical_json_of_line_without_hash"`
			FileLine string         `json:"file_line"`
		} `json:"entries"`
	} `json:"luna6_chain"`
	Paper struct {
		Text         string   `json:"text"`
		DigestHex    string   `json:"digest_hex"`
		Signatures   []string `json:"signatures"`
		TamperedText string   `json:"tampered_text"`
	} `json:"paper_signature"`
	Hand struct {
		Role, Note string
		From       string `json:"from_pub_b64"`
		To         string `json:"to_pub_b64"`
		Body       string `json:"message_canonical_body"`
		SigOld     string `json:"sig_old"`
		SigNew     string `json:"sig_new"`
	} `json:"handover"`
}

func load(t *testing.T) vectors {
	b, err := os.ReadFile("../../../docs/mobile/conformance_vectors.json")
	if err != nil {
		t.Fatal(err)
	}
	var v vectors
	dec := json.NewDecoder(stringsReader(string(b)))
	dec.UseNumber()
	if err := dec.Decode(&v); err != nil {
		t.Fatal(err)
	}
	return v
}

func fix(m map[string]any) { // json.Number -> int64
	for k, x := range m {
		if n, ok := x.(json.Number); ok {
			i, _ := n.Int64()
			m[k] = i
		}
	}
}

func TestCanonicalAndChainVectors(t *testing.T) {
	v := load(t)
	var lines []string
	for i, e := range v.Luna6.Entries {
		fix(e.Entry)
		body := map[string]any{}
		for k, x := range e.Entry {
			if k != "hash" {
				body[k] = x
			}
		}
		if c, _ := Canon(body); c != e.Canon {
			t.Fatalf("entry %d: canonical body differs:\n%s\n%s", i, c, e.Canon)
		}
		if c, _ := Canon(e.Entry); c != e.FileLine {
			t.Fatalf("entry %d: file line differs", i)
		}
		if h, _ := LineHash(e.Entry); h != e.Entry["hash"] {
			t.Fatalf("entry %d: hash differs", i)
		}
		lines = append(lines, e.FileLine)
	}
	if r := VerifyChain(lines); !r.OK || r.Count != 3 {
		t.Fatalf("chain should verify: %+v", r)
	}
}

func TestChainDetectsTampering(t *testing.T) {
	v := load(t)
	var lines []string
	for _, e := range v.Luna6.Entries {
		lines = append(lines, e.FileLine)
	}
	edited := append([]string{}, lines...)
	edited[1] = replaceOnce(edited[1], "no source", "no sourcX")
	if r := VerifyChain(edited); r.OK || r.BadIndex != 1 {
		t.Fatalf("edit not detected: %+v", r)
	}
	if r := VerifyChain([]string{lines[0], lines[2]}); r.OK || r.BadIndex != 1 {
		t.Fatalf("deletion not detected: %+v", r)
	}
	if r := VerifyChain([]string{lines[1], lines[0], lines[2]}); r.OK {
		t.Fatalf("reorder not detected")
	}
	if r := VerifyChain([]string{lines[0], "{}"}); r.OK {
		t.Fatalf("forged line not detected")
	}
	if r := VerifyChain(nil); !r.OK || r.Count != 0 || r.Head != Genesis {
		t.Fatalf("empty history should verify with the genesis head: %+v", r)
	}
}

func replaceOnce(s, old, new string) string {
	for i := 0; i+len(old) <= len(s); i++ {
		if s[i:i+len(old)] == old {
			return s[:i] + new + s[i+len(old):]
		}
	}
	panic("not found")
}

func TestCanonEscapingTraps(t *testing.T) {
	c, _ := Canon(map[string]any{"b": "<a & \"q\"> / 第7拍\u2028\x01", "a": int64(1)})
	want := "{\"a\":1,\"b\":\"<a & \\\"q\\\"> / 第7拍\u2028\\u0001\"}"
	if c != want {
		t.Fatalf("got %q want %q", c, want)
	}
	if _, err := Canon(map[string]any{"x": 1.5}); err == nil {
		t.Fatal("floats must be refused")
	}
}

func TestPaperSignatures(t *testing.T) {
	v := load(t)
	p := v.Paper
	if PaperDigest(p.Text) != p.DigestHex {
		t.Fatal("digest differs")
	}
	if n := DistinctValidSigners(p.Text, p.Signatures); n != 2 || PaperStatus(p.Text, p.Signatures) != "dual_signed" {
		t.Fatalf("want 2 signers, got %d", n)
	}
	if PaperStatus(p.Text, []string{p.Signatures[0], p.Signatures[0]}) != "draft" {
		t.Fatal("the same signature twice must not count as two signers")
	}
	if n := DistinctValidSigners(p.TamperedText, p.Signatures); n != 0 || PaperStatus(p.TamperedText, p.Signatures) != "draft" {
		t.Fatalf("tampered text must verify for nobody, got %d", n)
	}
	if DistinctValidSigners(p.Text, []string{"s2:AAAA:BBBB", "garbage", "x2:" + p.Signatures[0][3:]}) != 0 {
		t.Fatal("malformed signatures must count for nothing")
	}
}

func TestHandover(t *testing.T) {
	h := load(t).Hand
	if b, _ := HandoverBody(h.Role, h.From, h.To, h.Note); b != h.Body {
		t.Fatalf("body differs: %s", b)
	}
	if !VerifyHandover(h.Role, h.From, h.To, h.Note, h.SigOld, h.SigNew) {
		t.Fatal("hand-over should verify")
	}
	if VerifyHandover(h.Role, h.From, h.To, h.Note, h.SigOld, h.SigOld) {
		t.Fatal("same signature in both slots must be refused")
	}
	if VerifyHandover(h.Role, h.From, h.To, "changed", h.SigOld, h.SigNew) {
		t.Fatal("changed note must be refused")
	}
	if VerifyHandover(h.Role, h.From, h.From, h.Note, h.SigOld, h.SigNew) {
		t.Fatal("from == to must be refused")
	}
}
