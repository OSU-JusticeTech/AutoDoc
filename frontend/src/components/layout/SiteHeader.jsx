import { Link } from 'react-router-dom'
import OhioStateNav from './OhioStateNav'
import useAuth from '../../hooks/useAuth'

function makeMainFocusable() {
  const main = document.getElementById('main-content')
  if (main) main.tabIndex = -1
}

function SiteHeader() {
  const { user, isLoading, signOut } = useAuth()

  return (
    <header>
      <a className="autodoc-skip-link" href="#main-content" onClick={makeMainFocusable}>
        Skip to main content
      </a>
      <OhioStateNav />
      <div id="masthead" className="bux-header">
        <div className="bux-container autodoc-masthead">
          <div className="bux-header__col bux-header__col--left">
            <div className="bux-header__site-name-container">
              <div className="bux-header__site-name">
                <Link className="bux-header__site-name__link" to="/">
                  <span className="bux-header__site-name__link__text">AutoDoc</span>
                </Link>
                <div className="bux-header__site-name-slogan">Nonprofit document assistant</div>
              </div>
            </div>
          </div>

          {isLoading && !user && <div className="autodoc-account" aria-hidden="true" />}
          {user && (
            <div className="autodoc-account">
              <div>
                <span>Signed in as</span>
                <strong>{user.name}</strong>
                {user.username && user.username !== user.name && <span>{user.username}</span>}
              </div>
              <button className="bux-button bux-button--small" type="button" onClick={() => signOut()}>
                Sign out
              </button>
            </div>
          )}
        </div>
      </div>
    </header>
  )
}

export default SiteHeader
