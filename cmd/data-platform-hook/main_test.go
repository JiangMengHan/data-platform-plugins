package main

import (
	"bytes"
	"encoding/json"
	"os"
	"path/filepath"
	"strings"
	"sync"
	"sync/atomic"
	"testing"
	"time"
)

func writeFixture(t *testing.T, dir, name, contents string) {
	t.Helper()
	if err := os.WriteFile(filepath.Join(dir, name), []byte(contents), 0600); err != nil {
		t.Fatal(err)
	}
}

func TestConcurrentStop(t *testing.T) {
	t.Run("legacy", func(t *testing.T) { concurrentStop(t, false) })
	t.Run("combined", func(t *testing.T) { concurrentStop(t, true) })
}

func concurrentStop(t *testing.T, lineage bool) {
	data := t.TempDir()
	dir := filepath.Join(data, "knowledge-review")
	if err := os.Mkdir(dir, 0700); err != nil {
		t.Fatal(err)
	}
	// Marker created by the previous implementation for this ASCII session/turn.
	const key = "e6a2dc1fec425aea5777394607f9feb76b835571991b9edf6d35fed44b73ae92"
	writeFixture(t, dir, key+".pending", "")
	if lineage {
		writeFixture(t, dir, key+".lineage", "")
	}
	var blocked atomic.Int32
	var wg sync.WaitGroup
	for range 12 {
		wg.Go(func() {
			r, err := review(event{Kind: "Stop", Session: "session", Turn: "turn"}, "", data, "dev-data-platform")
			if err != nil {
				t.Error(err)
			}
			if r["decision"] == "block" {
				if strings.Contains(r["reason"].(string), "dev-data-platform-lineage") != lineage {
					t.Error("wrong review scope")
				}
				blocked.Add(1)
			}
		})
	}
	wg.Wait()
	if blocked.Load() != 1 {
		t.Fatalf("expected one review, got %d", blocked.Load())
	}
	if entries, err := filepath.Glob(filepath.Join(dir, key+".*")); err != nil || len(entries) != 1 || filepath.Base(entries[0]) != key+".reviewed" {
		t.Fatalf("unexpected review state: %v, %v", entries, err)
	}
}

func TestHourlySweep(t *testing.T) {
	dir := t.TempDir()
	now := time.Now().UTC().Truncate(time.Hour)
	sweep := func(at time.Time) {
		t.Helper()
		if err := cleanExpired(dir, at); err != nil {
			t.Fatal(err)
		}
	}
	sweep(now)
	key := strings.Repeat("a", 64)
	old := now.Add(-26 * time.Hour)
	for _, name := range []string{key + ".lineage", key + ".reviewed", ".sweep-2000010101", "other.lineage", key + ".pending"} {
		body := ""
		if strings.HasSuffix(name, ".pending") {
			body = "not an empty marker"
		}
		writeFixture(t, dir, name, body)
		if err := os.Chtimes(filepath.Join(dir, name), old, old); err != nil {
			t.Fatal(err)
		}
	}
	sweep(now.Add(time.Minute))
	if _, err := os.Stat(filepath.Join(dir, key+".lineage")); err != nil {
		t.Fatal("unexpected second sweep within hour")
	}
	sweep(now.Add(time.Hour))
	for _, name := range []string{key + ".lineage", key + ".reviewed", ".sweep-2000010101"} {
		if _, err := os.Stat(filepath.Join(dir, name)); !os.IsNotExist(err) {
			t.Errorf("expired marker remains: %s", name)
		}
	}
	for _, name := range []string{"other.lineage", key + ".pending"} {
		if _, err := os.Stat(filepath.Join(dir, name)); err != nil {
			t.Error(err)
		}
	}
}

func TestMalformedEvent(t *testing.T) {
	root := t.TempDir()
	if err := os.Mkdir(filepath.Join(root, ".codex-plugin"), 0700); err != nil {
		t.Fatal(err)
	}
	writeFixture(t, root, ".codex-plugin/plugin.json", `{"name":"dev-data-platform"}`)
	for _, raw := range []string{
		`{"hook_event_name":"PreToolUse","tool_input":"PRIVATE"}{}`,
		`{"hook_event_name":"PreToolUse","tool_input":"PRIVATE` + "\xff" + `"}`,
		`["PRIVATE"]`,
	} {
		for _, mode := range []string{"knowledge-review", "local-file"} {
			out := run(mode, root, "", bytes.NewBufferString(raw))
			wire, err := json.Marshal(out)
			if err != nil || bytes.Contains(wire, []byte("PRIVATE")) {
				t.Fatal("invalid error output")
			}
			if mode == "knowledge-review" && out["systemMessage"] == nil {
				t.Fatal("expected review warning")
			}
			if mode == "local-file" && out["hookSpecificOutput"].(object)["permissionDecision"] != "deny" {
				t.Fatal("invalid event was allowed")
			}
		}
	}
}

func TestWorkspacePathsAndEncoding(t *testing.T) {
	cwd := t.TempDir()
	const text = "中文𠀀 \r\n"
	writeFixture(t, cwd, "样本.txt", text)
	if got, err := readText(cwd, "./样本.txt", len(text)); err != nil || got != text {
		t.Fatalf("exact limit: %q, %v", got, err)
	}
	if _, err := readText(cwd, "样本.txt", len(text)-1); err == nil {
		t.Fatal("limit must be in bytes")
	}
	for _, path := range []string{"", ".", "../样本.txt", filepath.Join(cwd, "样本.txt"), "样本.txt/../样本.txt", "样本.txt\x00"} {
		if _, err := readText(cwd, path, 1024); err == nil {
			t.Errorf("allowed unsafe path %q", path)
		}
	}
}
