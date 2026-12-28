use std::path::PathBuf;
use tauri::WebviewWindow;

/// Called from a blocking I/O worker. GTK owns the dialog on Tauri's GUI
/// thread and sends the selected path when the user has responded.
pub(crate) fn pick(
    window: &WebviewWindow,
    title: &'static str,
    filter: &'static str,
    extensions: &[&'static str],
    save_name: Option<&str>,
    _buttons: (&'static str, &'static str),
) -> Result<Option<PathBuf>, &'static str> {
    #[cfg(target_os = "linux")]
    {
        use gtk::prelude::*;
        use gtk::{FileChooserAction, FileChooserDialog, FileFilter, ResponseType};
        use std::{cell::RefCell, rc::Rc, sync::mpsc};

        let (sender, receiver) = mpsc::channel();
        let parent = window.clone();
        let extensions = extensions.to_vec();
        let save_name = save_name.map(str::to_owned);
        window
            .run_on_main_thread(move || {
                let Ok(parent) = parent.gtk_window() else {
                    let _ = sender.send(Err("Io"));
                    return;
                };
                let action = if save_name.is_some() {
                    FileChooserAction::Save
                } else {
                    FileChooserAction::Open
                };
                let dialog = FileChooserDialog::with_buttons(
                    Some(title),
                    Some(&parent),
                    action,
                    &[
                        (_buttons.0, ResponseType::Cancel),
                        (_buttons.1, ResponseType::Accept),
                    ],
                );
                dialog.set_modal(true);
                dialog.set_destroy_with_parent(true);
                dialog.set_local_only(true);
                dialog.set_default_response(ResponseType::Accept);
                let file_filter = FileFilter::new();
                file_filter.set_name(Some(filter));
                for ext in extensions {
                    file_filter.add_pattern(&format!("*.{ext}"));
                }
                dialog.add_filter(file_filter);
                if let Some(name) = save_name {
                    dialog.set_current_name(&name);
                    dialog.set_do_overwrite_confirmation(true);
                }

                let completion = Rc::new(RefCell::new(Some(sender)));
                dialog.connect_destroy({
                    let completion = Rc::clone(&completion);
                    move |_| {
                        if let Some(sender) = completion.borrow_mut().take() {
                            let _ = sender.send(Ok(None));
                        }
                    }
                });
                dialog.connect_response(move |dialog, response| {
                    let Some(sender) = completion.borrow_mut().take() else {
                        return;
                    };
                    let selected = if response == ResponseType::Accept {
                        dialog.filename().map(Some).ok_or("Io")
                    } else {
                        Ok(None)
                    };
                    dialog.hide();
                    if response != ResponseType::DeleteEvent {
                        dialog.close();
                    }
                    let _ = sender.send(selected);
                });
                dialog.present();
            })
            .map_err(|_| "Io")?;
        receiver.recv().map_err(|_| "Io")?
    }

    #[cfg(not(target_os = "linux"))]
    {
        let dialog = rfd::FileDialog::new()
            .set_parent(window)
            .set_title(title)
            .add_filter(filter, extensions);
        Ok(if let Some(name) = save_name {
            dialog.set_file_name(name).save_file()
        } else {
            dialog.pick_file()
        })
    }
}
