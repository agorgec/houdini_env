from preflight import utils


class GridMarketsEnvVars:
    """A class to manage environment variables for GridMarkets."""

    def __init__(self, env_vars=None):
        """Initialize the GridMarketsEnvVars instance.

        Args:
            env_vars (dict, optional): A dictionary of environment variables. Defaults to None.
        """
        self.env_vars = env_vars

    def add(self, name, value):
        """Add an environment variable.

        Args:
            name (str): The name of the environment variable.
            value (str, int): The value of the environment variable.
        """
        self.env_vars[name] = value

    def remove(self, name):
        """Remove an environment variable.

        Args:
            name (str): The name of the environment variable to remove.
        """
        del self.env_vars[name]

    def getVarsFromPath(self, path):
        """Get environment variables that match a specified path.

        Args:
            path (str): The path to compare against the environment variable values.

        Returns:
            list: A list of environment variable values that match the specified path.
        """
        values = []
        for name, value in self.env_vars.items():
            if utils.comparePaths(path, value):
                values.append(value)
        return values

    def __repr__(self):
        return f"GridMarketsEnvVars(env_vars={self.env_vars!r})"
