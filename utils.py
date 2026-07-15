import os


STATUS_VARIANTS = {
    'SAFE': 'success',
    'WARNING': 'warning',
    'BLOCKED': 'danger',
}


def get_file_extension(filename):
    return os.path.splitext(filename)[1]


def remove_uploaded_file(upload_folder, saved_filename):
    if saved_filename == 'N/A':
        return

    file_path = os.path.join(upload_folder, saved_filename)
    if os.path.exists(file_path):
        os.remove(file_path)


def status_variant(status):
    return STATUS_VARIANTS.get(status, 'secondary')
