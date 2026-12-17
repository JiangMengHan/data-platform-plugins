// Command data-platform-hook processes one Codex event. It never contacts the platform.
package main

import (
	"bytes"
	"encoding/json"
	"fmt"
	"io"
	"os"
	"path/filepath"
	"strings"
	"unicode/utf8"
)

type object = map[string]any

type event struct {
	Kind    string          `json:"hook_event_name"`
	Session string          `json:"session_id"`
	Turn    string          `json:"turn_id"`
	Tool    string          `json:"tool_name"`
	CWD     string          `json:"cwd"`
	Input   json.RawMessage `json:"tool_input"`
}

func main() {
	if len(os.Args) != 2 || (os.Args[1] != "local-file" && os.Args[1] != "knowledge-review") {
		fmt.Fprintln(os.Stderr, "usage: data-platform-hook local-file|knowledge-review")
		os.Exit(2)
	}
	result := run(os.Args[1], os.Getenv("PLUGIN_ROOT"), os.Getenv("PLUGIN_DATA"), os.Stdin)
	enc := json.NewEncoder(os.Stdout)
	enc.SetEscapeHTML(false)
	if enc.Encode(result) != nil {
		os.Exit(1)
	}
}

func run(mode, root, data string, in io.Reader) object {
	failure := func() object {
		if mode == "local-file" {
			return deny("本地配置文件展开钩子不可用，请核对插件安装和输入格式。")
		}
		return object{"systemMessage": "数据平台知识与血缘复核钩子不可用，本轮可能未执行结束前复核。请核对插件安装和数据目录权限。"}
	}
	// Keep the input bounded even when a tool result is attached to PostToolUse.
	const maxEvent = 64 << 20
	raw, err := io.ReadAll(io.LimitReader(in, maxEvent+1))
	var e event
	if err != nil || len(raw) > maxEvent || !utf8.Valid(raw) || json.Unmarshal(raw, &e) != nil || e.Kind == "" || !filepath.IsAbs(root) {
		return failure()
	}
	var manifest struct {
		Name string `json:"name"`
	}
	b, err := os.ReadFile(filepath.Join(root, ".codex-plugin", "plugin.json"))
	if err != nil || json.Unmarshal(b, &manifest) != nil {
		return failure()
	}
	name := manifest.Name
	switch name {
	case "data-platform", "dev-data-platform", "prod-data-platform":
	default:
		return failure()
	}
	if e.Kind == "PreToolUse" || e.Kind == "PostToolUse" {
		prefix := "mcp__" + strings.ReplaceAll(name, "-", "_") + "__"
		tool, ok := strings.CutPrefix(e.Tool, prefix)
		if !ok {
			return object{}
		}
		e.Tool = tool
	}
	if mode == "local-file" {
		return expandFile(e)
	}
	result, err := review(e, root, data, name)
	if err != nil {
		return failure()
	}
	return result
}

// UseNumber preserves large revision numbers and other unrelated input fields.
func decodeInput(raw json.RawMessage) (object, error) {
	var input object
	dec := json.NewDecoder(bytes.NewReader(raw))
	dec.UseNumber()
	err := dec.Decode(&input)
	return input, err
}
