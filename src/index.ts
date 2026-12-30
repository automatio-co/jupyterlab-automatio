import { JupyterFrontEnd, JupyterFrontEndPlugin } from '@jupyterlab/application';
import { Dialog, ICommandPalette, ToolbarButton, showDialog } from '@jupyterlab/apputils';
import { INotebookTracker, NotebookActions, NotebookPanel } from '@jupyterlab/notebook';
import { Widget } from '@lumino/widgets';

type Kind = 'ask' | 'search' | 'read';

const KINDS: Record<Kind, { label: string; hint: string; variable: string }> = {
  ask: {
    label: 'Ask the agent',
    hint: 'What should the agent find out or do? It writes the result into this notebook. A task can take a few minutes.',
    variable: 'answer'
  },
  search: { label: 'Search the web', hint: 'What do you want to find?', variable: 'results' },
  read: { label: 'Read a web page', hint: 'Address of the page, with https://', variable: 'page' }
};

class Form extends Widget implements Dialog.IBodyWidget<{ kind: Kind; text: string }> {
  private select = document.createElement('select');
  private text = document.createElement('textarea');

  constructor(kind: Kind) {
    super();
    this.addClass('jp-Automatio-form');
    for (const [value, { label }] of Object.entries(KINDS)) {
      this.select.add(new Option(label, value, false, value === kind));
    }
    this.select.setAttribute('aria-label', 'What to do');
    this.select.className = 'jp-mod-styled';
    this.text.className = 'jp-mod-styled';
    this.text.rows = 5;
    const hint = () => {
      this.text.placeholder = KINDS[this.select.value as Kind].hint;
      this.text.setAttribute('aria-label', this.text.placeholder);
    };
    this.select.addEventListener('change', hint);
    hint();
    this.node.append(this.select, this.text);
  }

  getValue() {
    return { kind: this.select.value as Kind, text: this.text.value.trim() };
  }
}

/** A JSON string is also a Python string, so quotes and line breaks in the text cannot leave it. */
export function cellSource(kind: Kind, text: string): string {
  const { variable } = KINDS[kind];
  return `from jupyterlab_automatio import ${kind}\n\n${variable} = ${kind}(${JSON.stringify(text)})\n${variable}`;
}

async function run(panel: NotebookPanel, kind: Kind) {
  const { button, value } = await showDialog({
    title: 'Automatio',
    body: new Form(kind),
    buttons: [Dialog.cancelButton(), Dialog.okButton({ label: 'Add and run the cell' })],
    focusNodeSelector: 'textarea'
  });
  if (!button.accept || !value?.text) {
    return;
  }
  const { content, context, sessionContext } = panel;
  // The button is there before the notebook's content is, and loading replaces every cell.
  await context.ready;
  await sessionContext.ready;
  if (content.activeCell?.model.sharedModel.getSource().trim() !== '') {
    NotebookActions.insertBelow(content);
  }
  NotebookActions.changeCellType(content, 'code');
  content.activeCell?.model.sharedModel.setSource(cellSource(value.kind, value.text));
  await NotebookActions.run(content, sessionContext);
}

const plugin: JupyterFrontEndPlugin<void> = {
  id: '@automatio-ai/jupyterlab-automatio:plugin',
  description: 'Ask an AI agent, search the web and read pages from a notebook',
  autoStart: true,
  requires: [INotebookTracker],
  optional: [ICommandPalette],
  activate: (app: JupyterFrontEnd, notebooks: INotebookTracker, palette: ICommandPalette | null) => {
    for (const kind of Object.keys(KINDS) as Kind[]) {
      const command = `automatio:${kind}`;
      app.commands.addCommand(command, {
        label: `Automatio: ${KINDS[kind].label}`,
        isEnabled: () => notebooks.currentWidget !== null,
        execute: () => (notebooks.currentWidget ? run(notebooks.currentWidget, kind) : undefined)
      });
      palette?.addItem({ command, category: 'Automatio' });
    }
    app.docRegistry.addWidgetExtension('Notebook', {
      createNew: (panel: NotebookPanel) => {
        const button = new ToolbarButton({
          label: 'Automatio',
          tooltip: 'Ask the agent, search the web or read a page',
          onClick: () => void run(panel, 'ask')
        });
        panel.toolbar.insertItem(10, 'automatio', button);
        return button;
      }
    });
  }
};

export default plugin;
