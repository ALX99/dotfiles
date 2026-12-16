-- Wildcard ranges include prereleases; only accept stable semver tags.
local stable = vim.version.range('*')
function stable:has(version)
  if type(version) == 'string' then version = vim.version.parse(version) end
  return version ~= nil and version.prerelease == nil
end

local libraries = {
  { src = 'https://github.com/nvim-mini/mini.nvim', version = stable },
}

if not vim.g.vscode then
  local group = vim.api.nvim_create_augroup('packages', { clear = true })
  vim.api.nvim_create_autocmd('PackChanged', {
    group = group,
    callback = function(ev)
      local name, kind = ev.data.spec.name, ev.data.kind
      if kind ~= 'install' and kind ~= 'update' then return end

      if name == 'fff.nvim' then
        if not ev.data.active then vim.cmd.packadd('fff.nvim') end
        require('fff.download').download_or_build_binary()
      elseif name == 'nvim-treesitter' then
        if not ev.data.active then vim.cmd.packadd('nvim-treesitter') end
        vim.cmd.TSUpdate()
      end
    end,
  })

  vim.list_extend(libraries, {
    'https://github.com/rebelot/kanagawa.nvim',
    'https://github.com/folke/flash.nvim',
  })
end

-- These packages expose Lua modules without startup scripts.
vim.pack.add(libraries, { load = false })

if not vim.g.vscode then
  vim.pack.add({
    'https://github.com/nvim-treesitter/nvim-treesitter',
    { src = 'https://github.com/dmtrKovalenko/fff.nvim', version = stable },
    { src = 'https://github.com/folke/snacks.nvim',      version = stable },
    { src = 'https://github.com/neovim/nvim-lspconfig',  version = 'master' },
  })

  -- Keep :Markview and its completions available, but build highlights and
  -- register rendering callbacks only when opening a supported document.
  vim.pack.add({ { src = 'https://github.com/OXY2DEV/markview.nvim', version = stable } }, { load = false })
  require('markview.commands').setup()
  Config.new_autocmd('FileType', {
    pattern = require('markview.spec').get({ 'preview', 'filetypes' }),
    once = true,
    callback = function() require('markview.autocmds').setup() end,
  })
end
