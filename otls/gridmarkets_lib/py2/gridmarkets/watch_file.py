from builtins import object


class WatchFile(object):
    def __init__(self, output_pattern, download_path):
        self.output_pattern = u'{}'.format(output_pattern)
        self.download_path = u'{}'.format(download_path)

    @property
    def serialize(self):
        return { self.output_pattern: self.download_path }
