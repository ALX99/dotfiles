-- nvim-lspconfig
if vim.g.vscode then return end

-- Install servers with mise; keep overrides in after/lsp/<name>.lua.
-- Only resolve a server's config once a matching buffer exists.
local servers = {
  astro = { 'astro' },
  docker_language_server = { 'dockerfile', 'yaml.docker-compose', 'hcl.docker-bake' },
  gopls = { 'go', 'gomod', 'gowork', 'gotmpl' },
  lua_ls = { 'lua' },
  oxlint = { 'javascript', 'javascriptreact', 'typescript', 'typescriptreact', 'vue', 'svelte', 'astro' },
  tsc = { 'javascript', 'javascriptreact', 'typescript', 'typescriptreact' },
}

local function setup()
  vim.lsp.config('*', { capabilities = require('mini.completion').get_lsp_capabilities() })
  vim.lsp.handlers["window/showMessage"] = function(_, result, ctx)
    if not (result and result.message) then return end
    local client = ctx and ctx.client_id and vim.lsp.get_client_by_id(ctx.client_id)
    local prefix = client and ("[LSP] [" .. client.name .. "]") or "[LSP]"
    -- LSP MessageType: 1=Error, 2=Warning, 3=Info, 4=Log, 5=Debug (LSP 3.18+)
    local level = ({ [1] = vim.log.levels.ERROR, [2] = vim.log.levels.WARN, [3] = vim.log.levels.INFO, [4] = vim.log.levels.DEBUG, [5] = vim.log.levels.DEBUG })
        [result.type] or vim.log.levels.INFO
    vim.notify(prefix .. " " .. result.message, level)
  end
  vim.lsp.codelens.enable(true)
end

for name, filetypes in pairs(servers) do
  Config.new_autocmd('FileType', {
    pattern = filetypes,
    once = true,
    callback = function()
      if setup then
        setup()
        setup = nil
      end
      vim.lsp.enable(name)
    end,
  })
end
