alias acc='claude --permission-mode auto'
alias acco='acc --model opus --effort medium'
alias accf='acc --model fable --effort medium'
alias accs='acc --model sonnet --effort medium'
# Herdr only learns Codex session ids when Codex runs without its shared app-server.
alias codex='codex --no-daemon'
alias acd='codex --sandbox workspace-write --ask-for-approval on-request -c approvals_reviewer=auto_review -c sandbox_workspace_write.network_access=true'
alias acda='acd --model gpt-6.2-astra -c model_reasoning_effort=medium'
alias acds='acd --model gpt-6.2-sol -c model_reasoning_effort=medium'
alias acdt='acd --model gpt-6.1-terra -c model_reasoning_effort=medium'
alias acdl='acd --model gpt-6-luna -c model_reasoning_effort=xhigh'
alias acu='cursor-agent --auto-review --sandbox enabled'
alias lg='lazygit'
alias h='herdr'
alias hu='hunk diff origin/main...HEAD'
alias box='ssh ar@box.local'
alias python= 'python3' 
alias update='brew update && brew upgrade && brew upgrade --cask --greedy && acc update && sync_skills'
alias venv='source ~/.venv/bin/activate'
alias vi=nvim
alias vim=nvim


export PS1='%n %1~ λ '

export EDITOR=nvim
[ -f ~/.api_keys ] && source ~/.api_keys

export PATH="/opt/homebrew/opt/node@22/bin:$PATH"

eval "$(fnm env --use-on-cd --shell zsh)"
export PATH="$HOME/.local/bin:$PATH"
