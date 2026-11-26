#!/usr/bin/env bash
# Sourced by HiveOS. Avoid exit or global shell options.
khs=0
stats=null
c3_phase=$(jq -r '.phase // empty' /hive/miners/custom/megaminer-powertuner/phase.json 2>/dev/null) || c3_phase=''
c3_summary=$(curl -fsS --max-time 2 http://127.0.0.1:18083/2/summary 2>/dev/null) || c3_summary=''
c3_phase2=$(jq -r '.phase // empty' /hive/miners/custom/megaminer-powertuner/phase.json 2>/dev/null) || c3_phase2=''
if [[ "$c3_phase" == "$c3_phase2" && -n "$c3_summary" && ( "$c3_phase" == owner || "$c3_phase" == owner-tune ) ]]; then
  c3_parsed=$(jq -ce 'select(type=="object" and (.hashrate.total|type)=="array") | def num: if type=="number" then . else 0 end; (.hashrate.total[0]|num) as $h | (.results.shares_good|num) as $a | (.results.shares_total|num) as $t | {hs:[$h],hs_units:"hs",uptime:(.uptime|num),ver:("1.0-rc1 / " + (.version // "unknown")),ar:[$a,([$t-$a,0]|max)],algo:(.algo // "unknown"),bus_numbers:[]}' <<< "$c3_summary" 2>/dev/null) || c3_parsed=''
  if [[ -n "$c3_parsed" ]]; then
    stats=$c3_parsed
    khs=$(jq -r '.hs[0]/1000' <<< "$stats")
  fi
fi
unset c3_summary c3_parsed c3_phase c3_phase2
